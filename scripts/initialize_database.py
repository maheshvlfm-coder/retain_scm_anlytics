#!/usr/bin/env python3
"""Initialize PostgreSQL and optionally load the generated retail_scm sample data."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DDL_DIR = ROOT / "database" / "ddl"
VIEW_DIR = ROOT / "database" / "views"
SEED_DIR = ROOT / "database" / "seed"
SAMPLE_DIR = ROOT / "data" / "sample"

LOAD_ORDER = [
    "dim_date",
    "dim_location",
    "dim_supplier",
    "dim_product",
    "dim_lane",
    "fact_promotion",
    "fact_demand",
    "fact_purchase_order",
    "fact_purchase_order_line",
    "fact_shipment",
    "fact_shipment_line",
    "fact_inventory_snapshot",
]


def read_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for line_number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].lstrip()
        if "=" not in line:
            raise ValueError(f"{path}:{line_number}: expected KEY=VALUE")
        key, value = line.split("=", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        values[key.strip()] = value
    return values


def connection_settings(cli_url: str | None) -> tuple[str | None, dict[str, Any]]:
    file_env = read_env(ROOT / ".env")
    merged = {**file_env, **os.environ}
    url = cli_url or merged.get("DATABASE_URL")
    if url:
        return url, {}
    aliases = {
        "host": ("PGHOST", "POSTGRES_HOST", "DB_HOST"),
        "port": ("PGPORT", "POSTGRES_PORT", "DB_PORT"),
        "dbname": ("PGDATABASE", "POSTGRES_DB", "DB_NAME"),
        "user": ("PGUSER", "POSTGRES_USER", "DB_USER"),
        "password": ("PGPASSWORD", "POSTGRES_PASSWORD", "DB_PASSWORD"),
    }
    kwargs = {}
    for parameter, names in aliases.items():
        value = next((merged[name] for name in names if merged.get(name)), None)
        if value:
            kwargs[parameter] = int(value) if parameter == "port" else value
    kwargs.setdefault("host", "localhost")
    kwargs.setdefault("port", 5432)
    kwargs.setdefault("dbname", "postgres")
    return None, kwargs


def load_driver() -> tuple[str, Any]:
    try:
        import psycopg  # type: ignore

        return "psycopg3", psycopg
    except ImportError:
        try:
            import psycopg2  # type: ignore

            return "psycopg2", psycopg2
        except ImportError as exc:
            raise RuntimeError(
                "PostgreSQL driver not installed. Install either 'psycopg[binary]' or 'psycopg2-binary'."
            ) from exc


def digest(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def validate_sample_files() -> dict[str, Any]:
    manifest_path = SAMPLE_DIR / "manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(
            f"Missing {manifest_path}. Run scripts/generate_sample_data.py first."
        )
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    listed = {Path(item["path"]).name: item for item in manifest["files"]}
    expected = {f"{table}.csv" for table in LOAD_ORDER}
    missing = expected - set(listed)
    if missing:
        raise ValueError(f"Manifest is missing required files: {', '.join(sorted(missing))}")
    for name in sorted(expected):
        path = SAMPLE_DIR / name
        if not path.exists():
            raise FileNotFoundError(path)
        item = listed[name]
        if digest(path) != item["sha256"]:
            raise ValueError(f"Checksum mismatch for {path}; regenerate the dataset.")
        with path.open(newline="", encoding="utf-8") as handle:
            reader = csv.reader(handle)
            try:
                next(reader)
            except StopIteration as exc:
                raise ValueError(f"{path} has no header") from exc
            actual_rows = sum(1 for _ in reader)
        if actual_rows != item["rows"]:
            raise ValueError(
                f"Row-count mismatch for {path}: expected {item['rows']}, found {actual_rows}"
            )
    return manifest


def execute_sql_directory(connection: Any, directory: Path) -> None:
    for path in sorted(directory.glob("*.sql")):
        sql = path.read_text(encoding="utf-8")
        with connection.cursor() as cursor:
            cursor.execute(sql)
        print(f"Applied {path.relative_to(ROOT)}")


def quote_identifier(identifier: str) -> str:
    if not identifier.replace("_", "").isalnum():
        raise ValueError(f"Unsafe SQL identifier: {identifier}")
    return f'"{identifier}"'


def copy_csv(connection: Any, driver_name: str, table: str, path: Path) -> None:
    with path.open(newline="", encoding="utf-8") as handle:
        header = next(csv.reader(handle))
    columns = ", ".join(quote_identifier(column) for column in header)
    statement = (
        f"COPY retail_scm.{quote_identifier(table)} ({columns}) "
        "FROM STDIN WITH (FORMAT CSV, HEADER TRUE)"
    )
    with connection.cursor() as cursor:
        if driver_name == "psycopg3":
            with cursor.copy(statement) as copy:
                with path.open("r", encoding="utf-8", newline="") as handle:
                    while chunk := handle.read(65536):
                        copy.write(chunk)
        else:
            with path.open("r", encoding="utf-8", newline="") as handle:
                cursor.copy_expert(statement, handle)


def replace_sample_tables(connection: Any) -> None:
    table_names = ", ".join(f"retail_scm.{quote_identifier(table)}" for table in reversed(LOAD_ORDER))
    with connection.cursor() as cursor:
        cursor.execute(f"TRUNCATE TABLE {table_names} RESTART IDENTITY CASCADE")


def connect(driver: Any, url: str | None, kwargs: dict[str, Any]) -> Any:
    return driver.connect(url, **kwargs) if url else driver.connect(**kwargs)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database-url", help="Override DATABASE_URL from the repo-root .env.")
    parser.add_argument("--load-sample", action="store_true", help="Load data/sample CSV files.")
    parser.add_argument(
        "--replace",
        action="store_true",
        help="Truncate retail_scm sample tables before loading (requires --load-sample).",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Validate sample files and checksums without connecting to PostgreSQL.",
    )
    args = parser.parse_args()
    if args.replace and not args.load_sample:
        parser.error("--replace requires --load-sample")
    if args.check:
        manifest = validate_sample_files()
        print(
            f"Validated {len(manifest['files'])} files for "
            f"{manifest['dataset']} (seed {manifest['seed']})."
        )
        return

    manifest = validate_sample_files() if args.load_sample else None
    driver_name, driver = load_driver()
    url, kwargs = connection_settings(args.database_url)
    try:
        connection = connect(driver, url, kwargs)
    except Exception as exc:
        target = "DATABASE_URL" if url else f"{kwargs.get('host')}:{kwargs.get('port')}/{kwargs.get('dbname')}"
        raise RuntimeError(f"Could not connect to PostgreSQL at {target}: {exc}") from exc

    try:
        connection.autocommit = True
        execute_sql_directory(connection, DDL_DIR)
        if args.load_sample:
            connection.autocommit = False
            try:
                if args.replace:
                    replace_sample_tables(connection)
                for table in LOAD_ORDER:
                    path = SAMPLE_DIR / f"{table}.csv"
                    copy_csv(connection, driver_name, table, path)
                    print(f"Loaded {path.relative_to(ROOT)}")
                connection.commit()
            except Exception:
                connection.rollback()
                raise
            finally:
                connection.autocommit = True
        execute_sql_directory(connection, SEED_DIR)
        execute_sql_directory(connection, VIEW_DIR)
        assert manifest is None or manifest["network"]["active_lanes"] == 16
        print("Database initialization completed.")
    finally:
        connection.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)

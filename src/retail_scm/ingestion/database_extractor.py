"""Optional PostgreSQL extraction with a CSV fallback."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Iterable


class DatabaseExtractor:
    def __init__(self, dsn: str | None = None) -> None:
        self.dsn = dsn

    def extract(self, query: str, fallback_csv: str | Path | None = None) -> list[dict[str, Any]]:
        if self.dsn:
            try:
                import psycopg  # type: ignore

                with psycopg.connect(self.dsn) as connection:
                    with connection.cursor() as cursor:
                        cursor.execute(query)
                        columns = [item.name for item in cursor.description]
                        return [dict(zip(columns, row)) for row in cursor.fetchall()]
            except (ImportError, Exception):
                if fallback_csv is None:
                    raise
        if fallback_csv is None:
            raise ConnectionError("PostgreSQL unavailable and no fallback CSV was provided")
        with Path(fallback_csv).open(newline="", encoding="utf-8-sig") as handle:
            return list(csv.DictReader(handle))

    @staticmethod
    def write_generated_sample(path: str | Path, rows: Iterable[dict[str, Any]]) -> Path:
        rows = list(rows)
        if not rows:
            raise ValueError("Sample input requires at least one row")
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        return target

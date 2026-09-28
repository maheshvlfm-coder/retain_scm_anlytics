"""Run CSV/PostgreSQL extraction and validation."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from retail_scm.ingestion import DataValidator, DatabaseExtractor  # noqa: E402
from retail_scm.output import write_csv  # noqa: E402


def sample_rows() -> list[dict[str, object]]:
    return [
        {"sku": "SKU-001", "location": "STORE-01", "date": f"2026-01-{day:02d}",
         "demand": 8 + day % 5, "lead_time": 3, "on_hand": 100, "unit_cost": 12.5}
        for day in range(1, 29)
    ]


def run(input_csv: Path, output_dir: Path, dsn: str | None = None) -> Path:
    if not input_csv.exists():
        DatabaseExtractor.write_generated_sample(input_csv, sample_rows())
    rows = DatabaseExtractor(dsn).extract("SELECT * FROM demand_history", input_csv)
    valid, errors = DataValidator().validate(rows)
    DataValidator.write_errors(errors, output_dir / "validation_errors.csv")
    return write_csv(output_dir / "validated_input.csv", valid)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=Path("runtime/sample_input.csv"))
    parser.add_argument("--output", type=Path, default=Path("runtime/etl"))
    parser.add_argument("--dsn")
    args = parser.parse_args()
    print(run(args.input, args.output, args.dsn))

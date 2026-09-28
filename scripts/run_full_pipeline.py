"""Run resilient sample ETL followed by all simulation scenarios."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from run_etl import run as run_etl
from run_simulation import run as run_simulation
from build_powerbi_model import build as build_powerbi_model


ROOT = Path(__file__).resolve().parents[1]


def run(work_dir: Path, runs: int = 200, dsn: str | None = None) -> None:
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "generate_sample_data.py")],
        cwd=ROOT,
        check=True,
    )
    run_etl(work_dir / "sample_input.csv", work_dir / "etl", dsn)
    run_simulation(work_dir / "powerbi", runs, ROOT / "config" / "scenarios.yaml")
    build_powerbi_model(
        ROOT / "data" / "sample",
        work_dir / "powerbi",
        iterations=runs,
        seed=42,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("data"))
    parser.add_argument("--runs", type=int, default=200)
    parser.add_argument("--dsn")
    args = parser.parse_args()
    run(args.output, args.runs, args.dsn)
    print(f"Pipeline outputs written to {args.output}")

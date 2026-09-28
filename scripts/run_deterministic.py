"""Run the deterministic baseline before Monte Carlo scenarios."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from retail_scm.inventory import ReplenishmentEngine  # noqa: E402
from retail_scm.simulation import DailyEventEngine  # noqa: E402


def run(output: Path, days: int = 90) -> Path:
    policy = ReplenishmentEngine(
        reorder_point=45,
        target=100,
        moq=20,
        order_multiple=10,
    )
    rows = DailyEventEngine(policy).run(
        demand=[10.0] * days,
        lead_times=[3] * days,
        initial_on_hand=100,
    )
    for row in rows:
        expected = (
            float(row["beginning_inventory"])
            + float(row["receipts"])
            - float(row["sales"])
        )
        if abs(float(row["ending_inventory"]) - expected) > 1e-9:
            raise RuntimeError(f"Inventory reconciliation failed on day {row['day']}")

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/processed/deterministic_baseline.csv"),
    )
    parser.add_argument("--days", type=int, default=90)
    args = parser.parse_args()
    result = run(args.output, args.days)
    print(f"Deterministic baseline reconciled successfully: {result}")

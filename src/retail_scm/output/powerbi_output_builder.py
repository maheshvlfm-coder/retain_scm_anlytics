"""Build denormalized facts and small dimensions for Power BI."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .csv_writer import write_csv


class PowerBIOutputBuilder:
    def build(
        self,
        output_dir: str | Path,
        daily_results: list[dict[str, Any]],
        summaries: list[dict[str, Any]],
        recommendations: list[dict[str, Any]],
    ) -> dict[str, Path]:
        destination = Path(output_dir)
        days = sorted({int(row["day"]) for row in daily_results})
        scenarios = sorted({str(row.get("scenario", "baseline")) for row in daily_results})
        files = {
            "fact_inventory": write_csv(destination / "fact_inventory_daily.csv", daily_results),
            "dim_day": write_csv(destination / "dim_day.csv", [{"day_key": day} for day in days]),
            "dim_scenario": write_csv(
                destination / "dim_scenario.csv",
                [{"scenario_key": index + 1, "scenario": name} for index, name in enumerate(scenarios)],
            ),
            "kpi_summary": write_csv(destination / "kpi_summary.csv", summaries),
            "recommendations": write_csv(destination / "recommendations.csv", recommendations),
        }
        return files

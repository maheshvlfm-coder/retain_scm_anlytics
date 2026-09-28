"""Run 90-day supply-chain scenarios."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from retail_scm.analytics import build_recommendations  # noqa: E402
from retail_scm.inventory import ReplenishmentEngine  # noqa: E402
from retail_scm.output import PowerBIOutputBuilder  # noqa: E402
from retail_scm.simulation import DailyEventEngine, MonteCarloRunner, ScenarioManager  # noqa: E402


def run(output_dir: Path, runs: int = 200, scenario_file: Path | None = None) -> dict[str, Path]:
    default_scenarios = ROOT / "config" / "scenarios.yaml"
    manager = ScenarioManager.from_yaml(scenario_file or default_scenarios)
    policy = ReplenishmentEngine(reorder_point=45, target=100, moq=20, order_multiple=10)
    all_daily: list[dict[str, Any]] = []
    summaries, recommendations = [], []
    for index, (name, settings) in enumerate(manager.scenarios.items()):
        result = MonteCarloRunner(DailyEventEngine(policy), seed=42 + index * 1000).run(
            runs=runs, days=90, mean_demand=10, initial_on_hand=100,
            demand_multiplier=float(settings.get("demand_multiplier", 1)),
            lead_time_multiplier=float(settings.get("lead_time_multiplier", 1)),
        )
        for row in result["daily_results"]:
            row["scenario"] = name
        summary = {"scenario": name, **result["summary"]}
        all_daily.extend(result["daily_results"])
        summaries.append(summary)
        for item in build_recommendations(summary):
            recommendations.append({"scenario": name, **item})
    return PowerBIOutputBuilder().build(output_dir, all_daily, summaries, recommendations)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("runtime/simulation"))
    parser.add_argument("--runs", type=int, default=200)
    parser.add_argument("--scenarios", type=Path)
    args = parser.parse_args()
    for name, path in run(args.output, args.runs, args.scenarios).items():
        print(f"{name}: {path}")

"""Seeded Monte Carlo orchestration."""

from __future__ import annotations

from typing import Any

from ..analytics.service_metrics import service_metrics
from .daily_event_engine import DailyEventEngine
from .demand_generator import DemandGenerator
from .lead_time_generator import LeadTimeGenerator


class MonteCarloRunner:
    def __init__(self, engine: DailyEventEngine, seed: int = 42) -> None:
        self.engine = engine
        self.seed = seed

    def run(
        self,
        runs: int = 100,
        days: int = 90,
        mean_demand: float = 10,
        lead_time_history: list[float] | None = None,
        initial_on_hand: float = 100,
        demand_multiplier: float = 1,
        lead_time_multiplier: float = 1.0,
        supplier_availability: float = float("inf"),
    ) -> dict[str, Any]:
        if runs <= 0 or days <= 0:
            raise ValueError("runs and days must be positive")
        simulations, metrics = [], []
        for run_index in range(runs):
            demand = DemandGenerator(self.seed + run_index).poisson(mean_demand, days, demand_multiplier)
            lead_times = LeadTimeGenerator(self.seed + run_index).empirical(
                lead_time_history or [2, 3, 4], days, lead_time_multiplier
            )
            rows = self.engine.run(demand, lead_times, initial_on_hand, supplier_availability)
            for row in rows:
                row["run"] = run_index + 1
            simulations.extend(rows)
            metrics.append(service_metrics(rows))
        keys = metrics[0]
        summary = {key: sum(float(item[key]) for item in metrics) / runs for key in keys}
        summary.update({"runs": runs, "days": days})
        return {"summary": summary, "daily_results": simulations}

"""Demand feature calculations."""

from __future__ import annotations

import math
import statistics
from collections.abc import Iterable


def demand_features(values: Iterable[float]) -> dict[str, float]:
    demand = [max(0.0, float(value)) for value in values]
    if not demand:
        return {"mean_demand": 0.0, "std_demand": 0.0, "cv_demand": 0.0}
    mean = statistics.fmean(demand)
    std = statistics.pstdev(demand) if len(demand) > 1 else 0.0
    return {
        "mean_demand": mean,
        "std_demand": std,
        "cv_demand": std / mean if mean else 0.0,
        "total_demand": math.fsum(demand),
    }

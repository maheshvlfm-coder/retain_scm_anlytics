"""Order amplification metrics."""

from __future__ import annotations

import statistics
from collections.abc import Iterable


def bullwhip_ratio(orders: Iterable[float], demand: Iterable[float]) -> float:
    order_values, demand_values = list(orders), list(demand)
    if len(order_values) < 2 or len(demand_values) < 2:
        return 0.0
    demand_variance = statistics.pvariance(demand_values)
    return statistics.pvariance(order_values) / demand_variance if demand_variance else 0.0

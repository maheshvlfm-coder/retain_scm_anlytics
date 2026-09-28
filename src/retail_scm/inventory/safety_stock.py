"""Safety-stock policies."""

from __future__ import annotations

import math
from statistics import NormalDist


def combined_variability_safety_stock(
    mean_daily_demand: float,
    std_daily_demand: float,
    mean_lead_time: float,
    std_lead_time: float = 0,
    service_level: float = 0.95,
) -> float:
    """Combined independent demand/lead-time variability safety stock."""
    if not 0.5 <= service_level < 1:
        raise ValueError("service_level must be in [0.5, 1)")
    values = (mean_daily_demand, std_daily_demand, mean_lead_time, std_lead_time)
    if any(value < 0 for value in values):
        raise ValueError("Inputs must be nonnegative")
    z_score = NormalDist().inv_cdf(service_level)
    variance = mean_lead_time * std_daily_demand**2 + mean_daily_demand**2 * std_lead_time**2
    return z_score * math.sqrt(variance)

"""Lead-time feature calculations."""

from __future__ import annotations

import statistics
from collections.abc import Iterable


def lead_time_features(values: Iterable[float]) -> dict[str, float]:
    lead_times = [max(0.0, float(value)) for value in values]
    if not lead_times:
        return {"mean_lead_time": 0.0, "std_lead_time": 0.0}
    return {
        "mean_lead_time": statistics.fmean(lead_times),
        "std_lead_time": statistics.pstdev(lead_times) if len(lead_times) > 1 else 0.0,
        "max_lead_time": max(lead_times),
    }

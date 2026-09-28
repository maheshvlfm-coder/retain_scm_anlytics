"""Customer-service KPIs."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any


def service_metrics(rows: Iterable[Mapping[str, Any]]) -> dict[str, float]:
    data = list(rows)
    demand = sum(float(row.get("demand", 0)) for row in data)
    sales = sum(float(row.get("sales", 0)) for row in data)
    stocked_days = sum(float(row.get("lost_sales", 0)) == 0 for row in data)
    return {
        "fill_rate": sales / demand if demand else 1.0,
        "cycle_service_level": stocked_days / len(data) if data else 1.0,
        "lost_sales": demand - sales,
        "total_demand": demand,
    }

"""Continuous-review reorder calculations."""

from __future__ import annotations

import math


def reorder_point(mean_daily_demand: float, mean_lead_time: float, safety_stock: float) -> float:
    return max(0.0, mean_daily_demand * mean_lead_time + safety_stock)


def target_level(mean_daily_demand: float, review_period: float, mean_lead_time: float, safety_stock: float) -> float:
    return max(0.0, mean_daily_demand * (review_period + mean_lead_time) + safety_stock)


def order_quantity(
    inventory_position: float,
    target: float,
    moq: float = 0,
    order_multiple: float = 1,
) -> float:
    if moq < 0 or order_multiple <= 0:
        raise ValueError("MOQ must be nonnegative and order_multiple positive")
    shortage = max(0.0, target - inventory_position)
    if shortage == 0:
        return 0.0
    required = max(shortage, moq)
    return math.ceil(required / order_multiple) * order_multiple

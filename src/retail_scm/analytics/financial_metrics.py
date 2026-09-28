"""Simple inventory economics."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any


def financial_metrics(
    rows: Iterable[Mapping[str, Any]],
    unit_cost: float,
    unit_price: float,
    daily_holding_rate: float = 0,
    lost_sale_penalty: float = 0,
) -> dict[str, float]:
    data = list(rows)
    sales = sum(float(row.get("sales", 0)) for row in data)
    lost = sum(float(row.get("lost_sales", 0)) for row in data)
    average_inventory = (
        sum(float(row.get("ending_inventory", 0)) for row in data) / len(data) if data else 0
    )
    revenue = sales * unit_price
    cogs = sales * unit_cost
    holding_cost = sum(float(row.get("ending_inventory", 0)) for row in data) * unit_cost * daily_holding_rate
    lost_sales_cost = lost * lost_sale_penalty
    return {
        "revenue": revenue, "cogs": cogs, "holding_cost": holding_cost,
        "lost_sales_cost": lost_sales_cost,
        "gross_contribution": revenue - cogs - holding_cost - lost_sales_cost,
        "average_inventory": average_inventory,
    }

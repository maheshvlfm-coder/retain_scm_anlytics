"""Inventory state features."""


def inventory_position(on_hand: float, on_order: float = 0, backorders: float = 0) -> float:
    return float(on_hand) + float(on_order) - float(backorders)


def days_of_supply(on_hand: float, mean_daily_demand: float) -> float:
    return float("inf") if mean_daily_demand <= 0 else max(0.0, on_hand) / mean_daily_demand

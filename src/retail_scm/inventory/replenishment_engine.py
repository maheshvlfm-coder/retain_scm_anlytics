"""Inventory ordering engine."""

from __future__ import annotations

from dataclasses import dataclass

from ..transformation.inventory_features import inventory_position
from .reorder_policy import order_quantity


@dataclass
class ReplenishmentEngine:
    reorder_point: float
    target: float
    moq: float = 0
    order_multiple: float = 1

    def recommend(self, on_hand: float, on_order: float = 0, backorders: float = 0) -> float:
        position = inventory_position(on_hand, on_order, backorders)
        if position > self.reorder_point:
            return 0.0
        return order_quantity(position, self.target, self.moq, self.order_multiple)

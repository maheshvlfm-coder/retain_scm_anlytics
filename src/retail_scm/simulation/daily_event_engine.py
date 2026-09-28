"""Deterministic daily event simulation.

Sequence per day: receive due shipments, realize store demand, record lost
sales, review inventory, allocate supplier stock, then schedule shipment.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence

from ..inventory.replenishment_engine import ReplenishmentEngine


class DailyEventEngine:
    def __init__(self, policy: ReplenishmentEngine) -> None:
        self.policy = policy

    def run(
        self,
        demand: Sequence[float],
        lead_times: Sequence[int],
        initial_on_hand: float,
        supplier_availability: float | Sequence[float] = float("inf"),
    ) -> list[dict[str, float | int]]:
        if len(lead_times) < len(demand):
            raise ValueError("A lead time is required for every simulated day")
        on_hand = max(0.0, float(initial_on_hand))
        pipeline: dict[int, float] = defaultdict(float)
        upstream_backorders = 0.0
        results: list[dict[str, float | int]] = []
        for day, raw_demand in enumerate(demand, start=1):
            beginning = on_hand
            receipts = pipeline.pop(day, 0.0)
            on_hand += receipts
            daily_demand = max(0.0, float(raw_demand))
            sales = min(on_hand, daily_demand)
            lost_sales = daily_demand - sales
            on_hand -= sales
            on_order = sum(pipeline.values()) + upstream_backorders
            requested = self.policy.recommend(on_hand, on_order, 0)
            total_request = requested + upstream_backorders
            available = self._availability(supplier_availability, day - 1)
            shipped = min(total_request, available)
            upstream_backorders = total_request - shipped
            if shipped:
                arrival_day = day + max(1, int(lead_times[day - 1]))
                pipeline[arrival_day] += shipped
            expected_ending = beginning + receipts - sales
            if abs(on_hand - expected_ending) > 1e-9:
                raise AssertionError("Inventory reconciliation failed")
            results.append({
                "day": day, "beginning_inventory": beginning, "receipts": receipts,
                "demand": daily_demand, "sales": sales, "lost_sales": lost_sales,
                "ending_inventory": on_hand, "order_requested": requested,
                "order_shipped": shipped, "upstream_backorders": upstream_backorders,
                "inventory_position": on_hand + sum(pipeline.values()) - upstream_backorders,
            })
        return results

    @staticmethod
    def _availability(value: float | Sequence[float], index: int) -> float:
        if isinstance(value, (int, float)):
            return max(0.0, float(value))
        return max(0.0, float(value[index])) if index < len(value) else 0.0

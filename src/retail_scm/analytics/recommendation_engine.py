"""Actionable recommendations from KPIs."""

from __future__ import annotations

from collections.abc import Mapping


def build_recommendations(metrics: Mapping[str, float]) -> list[dict[str, str]]:
    recommendations: list[dict[str, str]] = []
    if metrics.get("fill_rate", 1) < 0.95:
        recommendations.append({
            "priority": "high", "area": "service",
            "recommendation": "Increase safety stock or shorten replenishment lead time.",
        })
    if metrics.get("bullwhip_ratio", 0) > 1:
        recommendations.append({
            "priority": "medium", "area": "ordering",
            "recommendation": "Reduce order batching and share demand signals upstream.",
        })
    if metrics.get("average_inventory", 0) > metrics.get("total_demand", 0):
        recommendations.append({
            "priority": "low", "area": "working_capital",
            "recommendation": "Review target inventory and order multiples.",
        })
    if not recommendations:
        recommendations.append({
            "priority": "low", "area": "monitoring",
            "recommendation": "Policy meets current thresholds; continue monitoring.",
        })
    return recommendations

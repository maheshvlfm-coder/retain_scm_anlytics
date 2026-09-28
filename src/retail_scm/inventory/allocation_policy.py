"""Fair upstream allocation policies."""

from __future__ import annotations

from collections.abc import Mapping


def proportional_allocation(available: float, requests: Mapping[str, float]) -> dict[str, float]:
    clean = {key: max(0.0, float(value)) for key, value in requests.items()}
    total = sum(clean.values())
    if total <= 0 or available <= 0:
        return {key: 0.0 for key in clean}
    ratio = min(1.0, available / total)
    return {key: value * ratio for key, value in clean.items()}

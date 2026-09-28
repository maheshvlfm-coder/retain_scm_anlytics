"""Seeded, nonnegative lead-time generation."""

from __future__ import annotations

import random
from collections.abc import Sequence


class LeadTimeGenerator:
    def __init__(self, seed: int | None = None) -> None:
        self.random = random.Random(seed)

    def empirical(
        self,
        history: Sequence[float],
        periods: int,
        multiplier: float = 1.0,
    ) -> list[int]:
        if not history:
            raise ValueError("Lead-time history cannot be empty")
        if multiplier <= 0:
            raise ValueError("Lead-time multiplier must be positive")
        return [
            max(1, round(float(self.random.choice(history)) * multiplier))
            for _ in range(periods)
        ]

    def normal(
        self,
        mean: float,
        std: float,
        periods: int,
        multiplier: float = 1.0,
    ) -> list[int]:
        if std < 0:
            raise ValueError("Standard deviation must be nonnegative")
        if multiplier <= 0:
            raise ValueError("Lead-time multiplier must be positive")
        return [
            max(1, round(self.random.gauss(mean, std) * multiplier))
            for _ in range(periods)
        ]

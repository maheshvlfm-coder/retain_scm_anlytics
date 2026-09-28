"""Seeded demand generators."""

from __future__ import annotations

import math
import random
from collections.abc import Sequence


class DemandGenerator:
    def __init__(self, seed: int | None = None) -> None:
        self.random = random.Random(seed)

    def empirical(self, history: Sequence[float], periods: int, multiplier: float = 1) -> list[float]:
        if not history:
            raise ValueError("Demand history cannot be empty")
        return [max(0.0, float(self.random.choice(history)) * multiplier) for _ in range(periods)]

    def poisson(self, mean: float, periods: int, multiplier: float = 1) -> list[int]:
        if mean < 0 or multiplier < 0:
            raise ValueError("Mean and multiplier must be nonnegative")
        rate = mean * multiplier
        return [self._poisson(rate) for _ in range(periods)]

    def _poisson(self, rate: float) -> int:
        if rate == 0:
            return 0
        if rate > 30:
            return max(0, round(self.random.gauss(rate, math.sqrt(rate))))
        limit, product, count = math.exp(-rate), 1.0, 0
        while product > limit:
            count += 1
            product *= self.random.random()
        return count - 1

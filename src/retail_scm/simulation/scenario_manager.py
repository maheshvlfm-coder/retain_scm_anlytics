"""Scenario loading and baseline/surge/delay defaults."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


DEFAULT_SCENARIOS: dict[str, dict[str, float]] = {
    "baseline": {"demand_multiplier": 1.0, "lead_time_multiplier": 1.0},
    "demand_surge": {"demand_multiplier": 1.3, "lead_time_multiplier": 1.0},
    "lead_time_delay": {"demand_multiplier": 1.0, "lead_time_multiplier": 1.2},
}


class ScenarioManager:
    def __init__(self, scenarios: dict[str, dict[str, float]] | None = None) -> None:
        self.scenarios = scenarios or dict(DEFAULT_SCENARIOS)

    @classmethod
    def from_yaml(cls, path: str | Path) -> "ScenarioManager":
        text = Path(path).read_text(encoding="utf-8")
        try:
            import yaml  # type: ignore

            payload = yaml.safe_load(text)
        except ImportError:
            try:
                payload = json.loads(text)
            except json.JSONDecodeError as exc:
                raise RuntimeError("Install PyYAML, or provide JSON-compatible YAML") from exc
        scenarios: Any = payload.get("scenarios", payload)
        return cls({str(name): dict(values) for name, values in scenarios.items()})

    def get(self, name: str) -> dict[str, float]:
        if name not in self.scenarios:
            raise KeyError(f"Unknown scenario: {name}")
        return dict(self.scenarios[name])

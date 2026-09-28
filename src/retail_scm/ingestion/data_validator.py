"""Input validation that records every rejected field."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Iterable


class DataValidator:
    REQUIRED = ("sku", "location", "date", "demand")
    NONNEGATIVE = ("demand", "lead_time", "on_hand", "unit_cost")

    def validate(self, rows: Iterable[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        valid, errors = [], []
        for index, original in enumerate(rows, start=2):
            row = dict(original)
            row_errors = []
            for field in self.REQUIRED:
                if row.get(field) in (None, ""):
                    row_errors.append(self._error(index, field, row.get(field), "required"))
            for field in self.NONNEGATIVE:
                if row.get(field) not in (None, ""):
                    try:
                        row[field] = float(row[field])
                        if row[field] < 0:
                            raise ValueError
                    except (TypeError, ValueError):
                        row_errors.append(self._error(index, field, original.get(field), "must be nonnegative"))
            if row_errors:
                errors.extend(row_errors)
            else:
                valid.append(row)
        return valid, errors

    @staticmethod
    def _error(row: int, field: str, value: Any, message: str) -> dict[str, Any]:
        return {"row": row, "field": field, "value": value, "error": message}

    @staticmethod
    def write_errors(errors: Iterable[dict[str, Any]], path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        fields = ("row", "field", "value", "error")
        with target.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(errors)
        return target

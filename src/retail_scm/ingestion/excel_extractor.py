"""Spreadsheet and CSV extraction."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any


class ExcelExtractor:
    def extract(self, path: str | Path, sheet_name: str | None = None) -> list[dict[str, Any]]:
        source = Path(path)
        if source.suffix.lower() == ".csv":
            with source.open(newline="", encoding="utf-8-sig") as handle:
                return list(csv.DictReader(handle))
        try:
            from openpyxl import load_workbook  # type: ignore
        except ImportError as exc:
            raise RuntimeError("openpyxl is required to read Excel files") from exc
        workbook = load_workbook(source, read_only=True, data_only=True)
        sheet = workbook[sheet_name] if sheet_name else workbook.active
        rows = sheet.iter_rows(values_only=True)
        headers = [str(value) for value in next(rows)]
        return [dict(zip(headers, row)) for row in rows]

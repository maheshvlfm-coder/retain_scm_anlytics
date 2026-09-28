#!/usr/bin/env python3
"""Generate a deterministic, compact retail supply-chain pilot dataset."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable, Sequence
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile

SEED = 20260928
START_DATE = date(2026, 4, 1)
DAYS = 180
ROOT = Path(__file__).resolve().parents[1]
SAMPLE_DIR = ROOT / "data" / "sample"
INVALID_DIR = ROOT / "data" / "sample_invalid"
RAW_DIR = ROOT / "data" / "raw"


def poisson(rng: random.Random, mean: float) -> int:
    """Sample a Poisson variate without third-party dependencies."""
    threshold = math.exp(-mean)
    product = 1.0
    count = 0
    while product > threshold:
        count += 1
        product *= rng.random()
    return count - 1


def write_csv(path: Path, columns: Sequence[str], rows: Iterable[Sequence[object]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(columns)
        for row in rows:
            writer.writerow(row)
            count += 1
    return count


def excel_column(index: int) -> str:
    value = ""
    while index:
        index, remainder = divmod(index - 1, 26)
        value = chr(65 + remainder) + value
    return value


def write_xlsx(path: Path, sheet_name: str, rows: Sequence[Sequence[object]]) -> None:
    """Write a small standards-compliant XLSX template using only the stdlib."""
    path.parent.mkdir(parents=True, exist_ok=True)
    xml_rows = []
    for row_number, row in enumerate(rows, 1):
        cells = []
        for column_number, value in enumerate(row, 1):
            reference = f"{excel_column(column_number)}{row_number}"
            style = ' s="1"' if row_number == 1 else ""
            if isinstance(value, (int, float)):
                cells.append(f'<c r="{reference}"{style}><v>{value}</v></c>')
            else:
                text = escape(str(value))
                cells.append(
                    f'<c r="{reference}" t="inlineStr"{style}><is><t>{text}</t></is></c>'
                )
        xml_rows.append(f'<row r="{row_number}">{"".join(cells)}</row>')
    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" '
        'activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>'
        f'<sheetData>{"".join(xml_rows)}</sheetData><autoFilter ref="A1:'
        f'{excel_column(len(rows[0]))}{len(rows)}"/></worksheet>'
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/styles.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        '</Types>'
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="xl/workbook.xml"/></Relationships>'
    )
    workbook = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets><sheet name="{escape(sheet_name)}" sheetId="1" r:id="rId1"/></sheets></workbook>'
    )
    workbook_rels = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
        'Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" '
        'Target="styles.xml"/></Relationships>'
    )
    styles = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<fonts count="2"><font/><font><b/></font></fonts>'
        '<fills count="1"><fill><patternFill patternType="none"/></fill></fills>'
        '<borders count="1"><border/></borders>'
        '<cellStyleXfs count="1"><xf/></cellStyleXfs>'
        '<cellXfs count="2"><xf fontId="0" fillId="0" borderId="0" xfId="0"/>'
        '<xf fontId="1" fillId="0" borderId="0" xfId="0"/></cellXfs></styleSheet>'
    )
    with ZipFile(path, "w", ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("_rels/.rels", root_rels)
        archive.writestr("xl/workbook.xml", workbook)
        archive.writestr("xl/_rels/workbook.xml.rels", workbook_rels)
        archive.writestr("xl/styles.xml", styles)
        archive.writestr("xl/worksheets/sheet1.xml", sheet_xml)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def network_data() -> tuple[list[tuple], list[tuple], list[tuple], list[tuple]]:
    locations = [
        ("SUP01", "Western Consumer Products", "SUPPLIER", "Ahmedabad", "GJ", "IN", 23.0225, 72.5714, "", True),
        ("SUP02", "Deccan Home Essentials", "SUPPLIER", "Hyderabad", "TS", "IN", 17.3850, 78.4867, "", True),
        ("CDC01", "Nagpur Central DC", "CENTRAL_DC", "Nagpur", "MH", "IN", 21.1458, 79.0882, 180000, True),
        ("HUB01", "Pune Regional Hub", "HUB", "Pune", "MH", "IN", 18.5204, 73.8567, 55000, True),
        ("HUB02", "Indore Regional Hub", "HUB", "Indore", "MP", "IN", 22.7196, 75.8577, 48000, True),
        ("STR01", "Pune Central Store", "STORE", "Pune", "MH", "IN", 18.5314, 73.8446, 7000, True),
        ("STR02", "Nashik Road Store", "STORE", "Nashik", "MH", "IN", 19.9975, 73.7898, 6200, True),
        ("STR03", "Indore Vijay Nagar Store", "STORE", "Indore", "MP", "IN", 22.7533, 75.8937, 6800, True),
        ("STR04", "Bhopal MP Nagar Store", "STORE", "Bhopal", "MP", "IN", 23.2332, 77.4342, 6100, True),
    ]
    suppliers = [
        ("SUP01", "Western Consumer Products", "SUP01", 4, 94.50, True),
        ("SUP02", "Deccan Home Essentials", "SUP02", 5, 91.75, True),
    ]
    products = []
    categories = [
        ("Personal Care", "Shampoo"), ("Personal Care", "Bath Soap"),
        ("Home Care", "Floor Cleaner"), ("Home Care", "Dish Wash"),
        ("Packaged Food", "Breakfast Cereal"), ("Packaged Food", "Pasta"),
        ("Beverages", "Fruit Drink"), ("Beverages", "Green Tea"),
        ("Paper Goods", "Facial Tissue"), ("Paper Goods", "Kitchen Towel"),
    ]
    for index in range(20):
        category, name = categories[index // 2]
        cost = round(38 + index * 6.35, 2)
        products.append((
            f"SKU{index + 1:03d}", f"{name} {500 + (index % 4) * 250}ml",
            category, cost, round(cost * (1.28 + (index % 3) * 0.04), 2),
            6 + (index % 3) * 6, 180 + (index % 5) * 90,
            [0.95000, 0.97000, 0.98000, 0.99000][index % 4], True,
        ))
    routes = [
        ("SUP01", "CDC01", "ROAD", 4), ("SUP02", "CDC01", "ROAD", 5),
        ("CDC01", "HUB01", "ROAD", 2), ("CDC01", "HUB02", "ROAD", 2),
        ("HUB01", "STR01", "ROAD", 1), ("HUB01", "STR02", "ROAD", 1),
        ("HUB02", "STR03", "ROAD", 1), ("HUB02", "STR04", "ROAD", 1),
        ("SUP01", "HUB01", "ROAD", 5), ("SUP01", "HUB02", "ROAD", 6),
        ("SUP02", "HUB01", "ROAD", 6), ("SUP02", "HUB02", "ROAD", 5),
        ("CDC01", "STR01", "EXPRESS", 2), ("CDC01", "STR02", "EXPRESS", 2),
        ("HUB01", "HUB02", "ROAD", 2), ("HUB02", "HUB01", "ROAD", 2),
    ]
    lanes = [
        (f"LANE{index:02d}", origin, destination, mode, lead, 0.5 if lead <= 2 else 1.1,
         round(22 + lead * 11.5, 2), 4, True)
        for index, (origin, destination, mode, lead) in enumerate(routes, 1)
    ]
    return locations, suppliers, products, lanes


def generate() -> dict[str, int]:
    rng = random.Random(SEED)
    for directory in (SAMPLE_DIR, INVALID_DIR, RAW_DIR):
        directory.mkdir(parents=True, exist_ok=True)
    locations, suppliers, products, lanes = network_data()
    dates = [START_DATE + timedelta(days=offset) for offset in range(DAYS)]
    stores = ["STR01", "STR02", "STR03", "STR04"]
    sku_ids = [row[0] for row in products]
    product_cost = {row[0]: row[3] for row in products}
    counts: dict[str, int] = {}

    counts["dim_date.csv"] = write_csv(
        SAMPLE_DIR / "dim_date.csv",
        ["date_key", "calendar_date", "day_of_week", "day_name", "week_of_year",
         "month_number", "month_name", "quarter_number", "year_number", "is_weekend"],
        [(int(day.strftime("%Y%m%d")), day, day.isoweekday(), day.strftime("%A"),
          day.isocalendar().week, day.month, day.strftime("%B"), (day.month - 1) // 3 + 1,
          day.year, day.isoweekday() >= 6) for day in dates],
    )
    counts["dim_location.csv"] = write_csv(
        SAMPLE_DIR / "dim_location.csv",
        ["location_id", "location_name", "location_type", "city", "state_code",
         "country_code", "latitude", "longitude", "storage_capacity", "active"], locations,
    )
    counts["dim_supplier.csv"] = write_csv(
        SAMPLE_DIR / "dim_supplier.csv",
        ["supplier_id", "supplier_name", "location_id", "default_lead_days",
         "reliability_pct", "active"], suppliers,
    )
    counts["dim_product.csv"] = write_csv(
        SAMPLE_DIR / "dim_product.csv",
        ["sku_id", "sku_name", "category", "unit_cost", "unit_price", "units_per_case",
         "shelf_life_days", "default_service_level", "active"], products,
    )
    counts["dim_lane.csv"] = write_csv(
        SAMPLE_DIR / "dim_lane.csv",
        ["lane_id", "origin_location_id", "destination_location_id", "transport_mode",
         "nominal_lead_days", "lead_time_std_days", "cost_per_case",
         "min_order_cases", "active"], lanes,
    )

    promotions = []
    promotion_lookup: dict[tuple[str, str, date], str] = {}
    for store_index, store in enumerate(stores):
        for promo_index in range(3):
            sku = sku_ids[(store_index * 4 + promo_index * 3) % len(sku_ids)]
            start = START_DATE + timedelta(days=25 + store_index * 9 + promo_index * 47)
            end = min(start + timedelta(days=8), dates[-1])
            promo_id = f"PROMO-{store[-2:]}-{promo_index + 1}"
            promotions.append((promo_id, sku, store, start, end, 1.65 + 0.15 * promo_index,
                               ["Summer Saver", "Festival Feature", "Month-End Offer"][promo_index]))
            for day_offset in range((end - start).days + 1):
                promotion_lookup[(store, sku, start + timedelta(days=day_offset))] = promo_id
    counts["fact_promotion.csv"] = write_csv(
        SAMPLE_DIR / "fact_promotion.csv",
        ["promotion_id", "sku_id", "location_id", "start_date", "end_date",
         "uplift_factor", "promotion_name"], promotions,
    )

    demand_rows = []
    demand_by_key: dict[tuple[date, str, str], int] = {}
    for day in dates:
        for store_index, store in enumerate(stores):
            for sku_index, sku in enumerate(sku_ids):
                pattern = sku_index % 4
                base = 2.5 + (sku_index % 7) * 1.35 + store_index * 0.45
                promo_id = promotion_lookup.get((store, sku, day))
                mean = base
                if pattern == 1:
                    mean *= 1.45 if day.isoweekday() >= 6 else 0.85
                if promo_id:
                    mean *= 1.9
                quantity = 0 if pattern == 2 and rng.random() < 0.68 else poisson(rng, mean)
                lost = min(quantity, poisson(rng, 0.18) if rng.random() < 0.08 else 0)
                fulfilled = quantity - lost
                demand_by_key[(day, store, sku)] = quantity
                demand_rows.append((
                    day, int(day.strftime("%Y%m%d")), store, sku, quantity,
                    fulfilled, lost, promo_id or "",
                ))
    counts["fact_demand.csv"] = write_csv(
        SAMPLE_DIR / "fact_demand.csv",
        ["demand_date", "date_key", "location_id", "sku_id", "demand_quantity",
         "fulfilled_quantity", "lost_sales_quantity", "promotion_id"], demand_rows,
    )

    purchase_orders, purchase_lines = [], []
    shipments, shipment_lines = [], []
    po_number = shipment_number = 0
    lane_lead = {row[0]: row[4] for row in lanes}
    for lane_index, lane in enumerate(lanes):
        lane_id, origin, destination = lane[0], lane[1], lane[2]
        for offset in range(lane_index % 5, DAYS, 7):
            ship_date = START_DATE + timedelta(days=offset)
            lead = lane_lead[lane_id]
            planned = ship_date + timedelta(days=lead)
            delay = rng.choice([1, 1, 2, 3]) if rng.random() < 0.16 else 0
            actual = planned + timedelta(days=delay)
            arrived = actual <= dates[-1]
            partial = arrived and rng.random() < 0.09
            po_id = ""
            if origin.startswith("SUP") and destination == "CDC01":
                po_number += 1
                po_id = f"PO-{po_number:05d}"
            shipment_number += 1
            shipment_id = f"SHP-{shipment_number:05d}"
            status = "IN_TRANSIT"
            if arrived:
                status = "PARTIALLY_RECEIVED" if partial else "RECEIVED"
            shipments.append((
                shipment_id, lane_id, po_id, ship_date, planned,
                actual if arrived else "", status,
            ))
            selected_skus = [sku_ids[(shipment_number * 3 + item * 5) % 20] for item in range(3)]
            line_values = []
            for line_number, sku in enumerate(selected_skus, 1):
                shipped = (8 + rng.randrange(5, 24)) * products[int(sku[-3:]) - 1][5]
                received = 0 if not arrived else shipped
                if partial and line_number == 1:
                    received = max(0, shipped - products[int(sku[-3:]) - 1][5] * 2)
                shipment_lines.append((shipment_id, line_number, sku, shipped, received))
                line_values.append((line_number, sku, shipped, received))
            if po_id:
                supplier_id = origin
                po_status = status if status in {"PARTIALLY_RECEIVED", "RECEIVED"} else "OPEN"
                purchase_orders.append((po_id, supplier_id, destination, ship_date, planned, po_status))
                for line_number, sku, shipped, received in line_values:
                    purchase_lines.append((
                        po_id, line_number, sku, shipped, received, product_cost[sku],
                    ))
    counts["fact_purchase_order.csv"] = write_csv(
        SAMPLE_DIR / "fact_purchase_order.csv",
        ["purchase_order_id", "supplier_id", "destination_location_id", "order_date",
         "expected_date", "status"], purchase_orders,
    )
    counts["fact_purchase_order_line.csv"] = write_csv(
        SAMPLE_DIR / "fact_purchase_order_line.csv",
        ["purchase_order_id", "line_number", "sku_id", "ordered_quantity",
         "received_quantity", "unit_cost"], purchase_lines,
    )
    counts["fact_shipment.csv"] = write_csv(
        SAMPLE_DIR / "fact_shipment.csv",
        ["shipment_id", "lane_id", "purchase_order_id", "ship_date",
         "planned_arrival_date", "actual_arrival_date", "status"], shipments,
    )
    counts["fact_shipment_line.csv"] = write_csv(
        SAMPLE_DIR / "fact_shipment_line.csv",
        ["shipment_id", "line_number", "sku_id", "shipped_quantity",
         "received_quantity"], shipment_lines,
    )

    inventory_rows = []
    stock = {(store, sku): 55 + (index % 7) * 12 for store in stores for index, sku in enumerate(sku_ids)}
    for day_index, day in enumerate(dates):
        for store in stores:
            for sku in sku_ids:
                key = (store, sku)
                demand = demand_by_key[(day, store, sku)]
                if day_index % 7 == 0:
                    stock[key] += 35 + (int(sku[-3:]) % 6) * 8
                stock[key] = max(0, stock[key] - demand)
                reserved = min(stock[key], (demand + 3) // 4)
                in_transit = 25 + (int(sku[-3:]) % 5) * 6 if day_index % 7 >= 4 else 0
                backorder = max(0, demand - stock[key]) if stock[key] == 0 else 0
                inventory_rows.append((
                    day, int(day.strftime("%Y%m%d")), store, sku, stock[key],
                    reserved, in_transit, backorder,
                ))
        if day_index % 7 == 0:
            for location in ("CDC01", "HUB01", "HUB02"):
                multiplier = 9 if location == "CDC01" else 4
                for sku_index, sku in enumerate(sku_ids):
                    on_hand = multiplier * (90 + (sku_index % 6) * 15) + rng.randrange(0, 40)
                    inventory_rows.append((
                        day, int(day.strftime("%Y%m%d")), location, sku, on_hand,
                        on_hand // 12, on_hand // 5, 0,
                    ))
    counts["fact_inventory_snapshot.csv"] = write_csv(
        SAMPLE_DIR / "fact_inventory_snapshot.csv",
        ["snapshot_date", "date_key", "location_id", "sku_id", "on_hand_quantity",
         "reserved_quantity", "in_transit_quantity", "backorder_quantity"], inventory_rows,
    )

    write_xlsx(
        RAW_DIR / "product_overrides.xlsx",
        "Product Overrides",
        [
            ["sku_id", "default_service_level", "unit_cost", "active", "override_reason"],
            ["SKU001", 0.975, "", True, "Example only - replace or delete"],
        ],
    )
    write_xlsx(
        RAW_DIR / "lane_overrides.xlsx",
        "Lane Overrides",
        [
            ["lane_id", "nominal_lead_days", "lead_time_std_days", "cost_per_case", "active"],
            ["LANE01", 4, 1.1, "", True],
        ],
    )
    return counts


def write_invalid_samples() -> dict[str, int]:
    invalid_counts = {}
    invalid_counts["invalid_demand_unknown_sku.csv"] = write_csv(
        INVALID_DIR / "invalid_demand_unknown_sku.csv",
        ["demand_date", "date_key", "location_id", "sku_id", "demand_quantity",
         "fulfilled_quantity", "lost_sales_quantity", "promotion_id"],
        [("2026-09-27", 20260927, "STR01", "SKU999", 10, 10, 0, "")],
    )
    invalid_counts["invalid_demand_negative_quantity.csv"] = write_csv(
        INVALID_DIR / "invalid_demand_negative_quantity.csv",
        ["demand_date", "date_key", "location_id", "sku_id", "demand_quantity",
         "fulfilled_quantity", "lost_sales_quantity", "promotion_id"],
        [("2026-09-27", 20260927, "STR01", "SKU001", -5, 0, 0, "")],
    )
    invalid_counts["invalid_purchase_order_duplicate.csv"] = write_csv(
        INVALID_DIR / "invalid_purchase_order_duplicate.csv",
        ["purchase_order_id", "supplier_id", "destination_location_id", "order_date",
         "expected_date", "status"],
        [
            ("PO-DUPLICATE", "SUP01", "CDC01", "2026-09-20", "2026-09-24", "OPEN"),
            ("PO-DUPLICATE", "SUP02", "CDC01", "2026-09-21", "2026-09-26", "OPEN"),
        ],
    )
    invalid_counts["invalid_product_service_level.csv"] = write_csv(
        INVALID_DIR / "invalid_product_service_level.csv",
        ["sku_id", "sku_name", "category", "unit_cost", "unit_price", "units_per_case",
         "shelf_life_days", "default_service_level", "active"],
        [("SKU-BAD-SL", "Invalid service example", "Demo", 10, 15, 6, 180, 1.25, True)],
    )
    invalid_counts["invalid_shipment_line_receipt.csv"] = write_csv(
        INVALID_DIR / "invalid_shipment_line_receipt.csv",
        ["shipment_id", "line_number", "sku_id", "shipped_quantity", "received_quantity"],
        [("SHP-00001", 99, "SKU001", 100, 120)],
    )
    return invalid_counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=SEED, help="Reserved for manifest compatibility.")
    args = parser.parse_args()
    if args.seed != SEED:
        raise SystemExit(f"This reproducible fixture supports the fixed seed {SEED} only.")
    counts = generate()
    invalid_counts = write_invalid_samples()
    files = []
    for path in sorted(SAMPLE_DIR.glob("*.csv")):
        files.append({"path": path.relative_to(ROOT).as_posix(), "rows": counts[path.name],
                      "sha256": sha256(path), "bytes": path.stat().st_size})
    manifest = {
        "dataset": "retail_scm_pilot",
        "generation_version": "1.0.0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "seed": SEED,
        "start_date": START_DATE.isoformat(),
        "end_date": (START_DATE + timedelta(days=DAYS - 1)).isoformat(),
        "days": DAYS,
        "network": {"suppliers": 2, "central_dcs": 1, "hubs": 2, "stores": 4,
                    "skus": 20, "active_lanes": 16},
        "files": files,
    }
    (SAMPLE_DIR / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    invalid_manifest = {
        "purpose": "Deliberately invalid rows for validation demonstrations; never load as seed data.",
        "cases": {
            "invalid_demand_unknown_sku.csv": "Foreign-key violation: SKU999 does not exist.",
            "invalid_demand_negative_quantity.csv": "Check violation: demand quantity is negative.",
            "invalid_purchase_order_duplicate.csv": "Primary-key violation: duplicate order ID.",
            "invalid_product_service_level.csv": "Check violation: service level is above 1.",
            "invalid_shipment_line_receipt.csv": "Check violation: received exceeds shipped.",
        },
        "rows": invalid_counts,
    }
    (INVALID_DIR / "manifest.json").write_text(
        json.dumps(invalid_manifest, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Generated {sum(counts.values()):,} valid rows across {len(counts)} CSV files.")
    print(f"Manifest: {SAMPLE_DIR / 'manifest.json'}")


if __name__ == "__main__":
    main()

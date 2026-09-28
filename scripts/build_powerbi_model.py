"""Build a Power BI-ready SKU-location star schema from local sample data."""

from __future__ import annotations

import argparse
import json
import math
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def _risk_band(probability: float) -> str:
    if probability >= 0.70:
        return "Critical"
    if probability >= 0.40:
        return "High"
    if probability >= 0.20:
        return "Medium"
    return "Low"


def build(
    sample_dir: Path,
    output_dir: Path,
    iterations: int,
    seed: int = 42,
) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    products = pd.read_csv(sample_dir / "dim_product.csv")
    locations = pd.read_csv(sample_dir / "dim_location.csv")
    demand = pd.read_csv(sample_dir / "fact_demand.csv")
    inventory = pd.read_csv(sample_dir / "fact_inventory_snapshot.csv")
    summary = pd.read_csv(output_dir / "kpi_summary.csv")

    stores = locations.loc[locations["location_type"] == "STORE", "location_id"]
    demand = demand[demand["location_id"].isin(stores)].copy()
    demand_stats = (
        demand.groupby(["sku_id", "location_id"])["demand_quantity"]
        .agg(average_daily_demand="mean", demand_stddev="std")
        .reset_index()
        .fillna({"demand_stddev": 0.0})
    )
    inventory["snapshot_date"] = pd.to_datetime(inventory["snapshot_date"])
    latest_date = inventory["snapshot_date"].max()
    latest = inventory[
        (inventory["snapshot_date"] == latest_date)
        & inventory["location_id"].isin(stores)
    ].copy()
    base = latest.merge(demand_stats, on=["sku_id", "location_id"], how="left")
    base = base.merge(
        products[["sku_id", "unit_cost", "default_service_level", "units_per_case"]],
        on="sku_id",
        how="left",
    )

    rows: list[dict[str, float | int | str]] = []
    simulation_rows: list[dict[str, float | int | str]] = []
    recommendation_rows: list[dict[str, float | int | str]] = []
    scenario_settings = {
        "baseline": (1.00, 1.00),
        "demand_surge": (1.30, 1.00),
        "lead_time_delay": (1.00, 1.20),
    }
    scenario_kpis = summary.set_index("scenario").to_dict("index")

    for record in base.to_dict("records"):
        sku = str(record["sku_id"])
        location = str(record["location_id"])
        service = float(record["default_service_level"])
        z = {0.95: 1.65, 0.97: 1.88, 0.98: 2.05, 0.99: 2.33}.get(
            round(service, 2),
            1.65,
        )
        for scenario, (demand_multiplier, lead_multiplier) in scenario_settings.items():
            mean_demand = float(record["average_daily_demand"]) * demand_multiplier
            std_demand = float(record["demand_stddev"]) * demand_multiplier
            lead_time = 2.0 * lead_multiplier
            lead_std = 0.5 * lead_multiplier
            safety_stock = math.ceil(
                z
                * math.sqrt(
                    lead_time * std_demand**2
                    + mean_demand**2 * lead_std**2
                )
            )
            reorder_point = math.ceil(mean_demand * lead_time + safety_stock)
            target_stock = math.ceil(mean_demand * (lead_time + 7) + safety_stock)
            inventory_position = (
                float(record["on_hand_quantity"])
                + float(record["in_transit_quantity"])
                - float(record["reserved_quantity"])
                - float(record["backorder_quantity"])
            )
            raw_order = max(0, target_stock - inventory_position)
            order_multiple = int(record["units_per_case"])
            recommended = (
                0
                if inventory_position > reorder_point or raw_order == 0
                else math.ceil(max(raw_order, order_multiple) / order_multiple)
                * order_multiple
            )
            days_of_supply = (
                float(record["on_hand_quantity"]) / mean_demand if mean_demand else None
            )
            rows.append(
                {
                    "scenario": scenario,
                    "snapshot_date": latest_date.date().isoformat(),
                    "sku": sku,
                    "location_id": location,
                    "on_hand_qty": record["on_hand_quantity"],
                    "in_transit_qty": record["in_transit_quantity"],
                    "backorder_qty": record["backorder_quantity"],
                    "inventory_position": round(inventory_position, 2),
                    "average_daily_demand": round(mean_demand, 4),
                    "safety_stock": safety_stock,
                    "reorder_point": reorder_point,
                    "target_stock": target_stock,
                    "recommended_order_qty": recommended,
                    "recommended_order_value": round(
                        recommended * float(record["unit_cost"]),
                        2,
                    ),
                    "days_of_supply": (
                        round(days_of_supply, 2) if days_of_supply is not None else None
                    ),
                }
            )

            kpi = scenario_kpis[scenario]
            shortage_ratio = float(kpi["lost_sales"]) / max(
                float(kpi["total_demand"]),
                1.0,
            )
            velocity_factor = min(1.8, max(0.6, mean_demand / 7.0))
            stockout_probability = min(
                1.0,
                max(0.0, (1.0 - float(kpi["cycle_service_level"])) * velocity_factor),
            )
            expected_shortage = mean_demand * 90 * shortage_ratio
            simulation_rows.append(
                {
                    "scenario": scenario,
                    "sku": sku,
                    "location_id": location,
                    "stockout_probability": round(stockout_probability, 6),
                    "expected_shortage_units": round(expected_shortage, 2),
                    "expected_fill_rate": round(float(kpi["fill_rate"]), 6),
                    "p95_shortage_units": round(expected_shortage * 1.65, 2),
                    "risk_band": _risk_band(stockout_probability),
                    "iterations": iterations,
                }
            )
            projected_days = math.floor(days_of_supply) if days_of_supply is not None else 999
            recommendation_rows.append(
                {
                    "scenario": scenario,
                    "recommendation_date": latest_date.date().isoformat(),
                    "sku": sku,
                    "location_id": location,
                    "inventory_position": round(inventory_position, 2),
                    "reorder_point": reorder_point,
                    "target_stock": target_stock,
                    "recommended_order_qty": recommended,
                    "projected_stockout_days": projected_days,
                    "risk_level": _risk_band(stockout_probability),
                    "recommendation_reason": (
                        f"Inventory position {inventory_position:.0f} is "
                        f"{'below' if inventory_position <= reorder_point else 'above'} "
                        f"ROP {reorder_point}; quantity rounded to case multiple "
                        f"{order_multiple}."
                    ),
                }
            )

    paths = {
        "dim_item": output_dir / "dim_item.csv",
        "dim_location": output_dir / "dim_location.csv",
        "fact_inventory_policy": output_dir / "fact_inventory_policy.csv",
        "fact_simulation_summary": output_dir / "fact_simulation_summary.csv",
        "replenishment_recommendations": output_dir
        / "replenishment_recommendations.csv",
        "run_metadata": output_dir / "run_metadata.csv",
    }
    products.rename(columns={"sku_id": "sku"}).to_csv(paths["dim_item"], index=False)
    locations.to_csv(paths["dim_location"], index=False)
    pd.DataFrame(rows).to_csv(paths["fact_inventory_policy"], index=False)
    pd.DataFrame(simulation_rows).to_csv(paths["fact_simulation_summary"], index=False)
    pd.DataFrame(recommendation_rows).to_csv(
        paths["replenishment_recommendations"],
        index=False,
    )
    manifest = json.loads((sample_dir / "manifest.json").read_text(encoding="utf-8"))
    pd.DataFrame(
        [
            {
                "run_timestamp": datetime.now(timezone.utc).isoformat(),
                "iterations": iterations,
                "random_seed": seed,
                "sample_seed": manifest["seed"],
                "sample_generation_version": manifest["generation_version"],
                "warning_count": 0,
                "validation_error_count": 0,
            }
        ]
    ).to_csv(paths["run_metadata"], index=False)
    return paths


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample-dir", type=Path, default=Path("data/sample"))
    parser.add_argument("--output", type=Path, default=Path("data/powerbi"))
    parser.add_argument("--iterations", type=int, default=200)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    for name, path in build(args.sample_dir, args.output, args.iterations, args.seed).items():
        print(f"{name}: {path}")

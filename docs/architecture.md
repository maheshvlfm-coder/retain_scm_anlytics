# Architecture and processing flow

## Components

1. **PostgreSQL** stores item, supplier, inventory, demand, and lead-time records.
2. **Excel** supplies controlled SKU-level overrides without replacing source history.
3. **Python** validates data, resolves overrides, computes policy values, runs simulations, and exports CSVs.
4. **Power BI** reads curated CSVs and presents decisions, risks, and assumptions.

All services run on one Windows computer. No cloud account or gateway is required.

## Processing sequence

1. Load environment variables and YAML configuration.
2. Read PostgreSQL tables using a read-only pipeline connection where practical.
3. Read the Excel `overrides` sheet.
4. Validate required columns, types, uniqueness, ranges, and referential integrity.
5. Aggregate daily demand and actual supplier lead times by SKU.
6. Resolve each optional override using `override value if present, otherwise calculated value`.
7. Apply the selected scenario multipliers.
8. Calculate inventory position, safety stock, ROP, target stock, and constrained order quantity.
9. Run seeded Monte Carlo trials over the fixed 90-day horizon.
10. Assign risk bands from simulated stockout probability.
11. Write atomic, UTF-8 CSV exports and run metadata.
12. Refresh Power BI from the export folder.

## Source-of-truth precedence

For overridable values:

```text
valid Excel override > calculated historical value > configured default
```

The output should retain an `is_overridden` indicator and/or override audit export in the implementation track. Invalid overrides must be reported and must not silently replace a valid value.

## Reproducibility

A run is reproducible when source snapshots, configuration, scenario, horizon, iteration count, software version, and random seed are unchanged. `run_metadata.csv` records the principal run settings. The same seed should be reused across scenarios so differences primarily reflect scenario assumptions rather than unrelated random draws.

## Boundaries

- PostgreSQL credentials belong only in `.env`.
- YAML contains non-secret behavior and model settings.
- Excel is an override interface, not a transactional database.
- CSV is the stable handoff contract to Power BI.
- Power BI measures aggregate model output; business-policy formulas remain in Python.
- No macro-enabled workbook is required.

# Data contracts

CSV files use comma delimiters, headers, UTF-8 with BOM, ISO dates (`YYYY-MM-DD`), ISO timestamps, dot decimals, and blanks for missing optional values. File and column names use `snake_case`.

## `dim_item.csv`

One row per SKU.

- `sku` (text, required, unique)
- `item_name` (text, required)
- `category` (text, required)
- `supplier_id` (text, required)
- `supplier_name` (text)
- `unit_cost` (decimal, non-negative)
- `moq` (whole number, non-negative)
- `order_multiple` (whole number, greater than zero)

## `fact_inventory_policy.csv`

One row per run, scenario, and SKU. Composite key: `run_id`, `scenario`, `sku`.

Contains resolved inputs and deterministic outputs: inventory components, demand and lead-time statistics, service level/factor, inventory position, safety stock, reorder point, target stock, recommended order quantity/value, and days of supply.

## `fact_simulation_summary.csv`

One row per run, scenario, and SKU. Composite key: `run_id`, `scenario`, `sku`.

Contains `horizon_days`, `iterations`, `random_seed`, `stockout_probability`, `expected_shortage_units`, `expected_ending_inventory`, `expected_fill_rate`, and `risk_band`.

Probability/rate fields are decimal fractions from 0 to 1. Power BI formats them as percentages.

## `run_metadata.csv`

One row per run and scenario. Key: `run_id`, `scenario`.

Contains refresh timestamp, frozen horizon, iteration count, seed, source row count, warning count, and pipeline version. Use it for a dashboard assumptions panel and refresh audit.

## Power BI relationships

- `dim_item[sku]` (one) to both fact tables’ `[sku]` (many)
- A future scenario dimension may filter both facts by `[scenario]`
- Keep `run_id` in fact tables; filter reports to the latest successful run or add a run dimension
- Do not directly relate the two fact tables

## Quality gates

Before publishing:

- keys are nonblank and unique at their declared grain
- all fact SKUs exist in `dim_item`
- scenario is one of the three configured identifiers
- horizon is 90
- iterations are positive and normally 200 or 1000
- probabilities and fill rates are between 0 and 1
- quantities and values that cannot be negative pass range checks
- every stockout probability maps to exactly one risk band
- CSV files are written to temporary names and replaced together after success

The field-level Power BI metadata is in `powerbi/data_dictionary.csv`.

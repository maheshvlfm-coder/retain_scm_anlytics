# Power BI dashboard build guide

## 1. Load the CSVs

In Power BI Desktop, choose **Get data > Text/CSV** and load:

- `dim_item.csv`
- `dim_location.csv`
- `dim_scenario.csv`
- `fact_inventory_policy.csv`
- `fact_simulation_summary.csv`
- `replenishment_recommendations.csv`
- `run_metadata.csv`

In Power Query:

1. Promote headers if needed.
2. Set types from `data_dictionary.csv`.
3. Verify probabilities remain decimal values, not whole percentages.
4. Rename queries to match the filenames without `.csv`.
5. Choose **Close & Apply**.

For repeatable refreshes, create a text parameter named `ExportFolder` and use it as the folder prefix in every query.

## 2. Build the model

Create one-to-many, single-direction relationships:

- `dim_item[sku]` → `fact_inventory_policy[sku]`
- `dim_item[sku]` → `fact_simulation_summary[sku]`
- `dim_location[location_id]` → `fact_inventory_policy[location_id]`
- `dim_location[location_id]` → `fact_simulation_summary[location_id]`
- `dim_scenario[scenario]` → both fact tables on `[scenario]`

Do not relate the fact tables directly. Sort scenario display names explicitly.

Hide technical keys and numeric columns that report users should access only through measures. Add the measures from `dax_measures.md`.

## 3. Build report pages

### Executive Overview

- Cards: Inventory Value, Recommended Order Value, High or Critical SKUs, Expected Fill Rate
- Donut or bar: SKU count by risk band
- Bar: Recommended Order Value by category
- Table: top-risk SKUs with stockout probability, shortage units, and recommendation
- Slicers: scenario, category, region/location

Use the configured risk colors consistently: green, amber, orange, red.

### Network Inventory Health

- Matrix by SKU with on hand, on order, backorders, inventory position, ROP, target stock, recommended quantity, and value
- Conditional formatting when inventory position is below ROP
- Scatter plot: inventory value versus days of supply, sized by recommended order value
- Drill-through page or tooltip for an individual SKU
- Cards: Average Stockout Probability, Expected Shortage Units, Expected Fill Rate, Critical SKUs
- Location and category risk heat map

### Scenario Comparison

- Clustered columns for stockout probability by scenario
- Clustered columns for recommended order value by scenario
- Variance cards using the baseline comparison measures
- SKU detail matrix showing baseline, demand surge, and lead-time delay side by side

Avoid summing probabilities. Use averages for portfolio views and show unit-cost-weighted risk where it better represents financial exposure.

### Replenishment Recommendations

- Table: date, SKU, location, inventory position, ROP, target, recommended quantity, projected stockout days, risk, and reason
- Conditional formatting by risk level
- Cards: Recommended Order Qty, Recommended Order Value, SKUs Below ROP
- Slicers: scenario, category, location, and risk
- Add Latest Refresh UTC, Simulation Iterations, Simulation Seed, and Validation Warnings in a compact audit panel

## 4. Visual and usability standards

- Use a 16:9 canvas and a simple grid.
- Put slicers in the same position on each page.
- Use descriptive titles that respond to filters.
- Include units in labels and tooltips.
- Add an “as of” timestamp and selected scenario to every page.
- Use color for risk meaning, not decoration.
- Add alt text and do not rely on color alone.
- Validate totals against the CSVs before publishing screenshots.

## 5. Refresh

1. Run the Python pipeline and verify the output timestamps and iteration count.
2. Open the PBIX and select **Refresh**.
3. Check the audit panel on the Recommendations page first.
4. Confirm horizon, iterations, seed, and scenario.
5. Spot-check one SKU against the formula documentation.

For portfolio screenshots, use 1000 iterations and the configured seed for stable results. The 200-iteration default is intended for faster development.

## 6. Acceptance checklist

- All three scenarios are selectable.
- Horizon always displays 90 days.
- Risk bands match configured thresholds.
- Scenario comparisons use baseline as the reference.
- MOQ and order-multiple effects are visible at SKU level.
- No credentials or local absolute paths appear in report visuals.
- Refresh metadata and warnings are visible.
- KPI totals reconcile to the exported CSVs.

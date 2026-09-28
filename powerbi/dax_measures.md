# DAX measures

Create a dedicated empty table named `_Measures` and place these measures in it. Table names below match the CSV filenames without extensions.

```dax
Inventory Value =
SUMX (
    fact_inventory_policy,
    fact_inventory_policy[on_hand_qty] * RELATED ( dim_item[unit_cost] )
)
```

```dax
Inventory Position =
SUM ( fact_inventory_policy[inventory_position] )
```

```dax
Recommended Order Qty =
SUM ( fact_inventory_policy[recommended_order_qty] )
```

```dax
Recommended Order Value =
SUM ( fact_inventory_policy[recommended_order_value] )
```

```dax
SKUs Below ROP =
CALCULATE (
    DISTINCTCOUNT ( fact_inventory_policy[sku] ),
    FILTER (
        fact_inventory_policy,
        fact_inventory_policy[inventory_position]
            < fact_inventory_policy[reorder_point]
    )
)
```

```dax
SKUs Assessed =
DISTINCTCOUNT ( fact_simulation_summary[sku] )
```

```dax
Average Stockout Probability =
AVERAGE ( fact_simulation_summary[stockout_probability] )
```

```dax
Risk-Weighted Stockout Probability =
DIVIDE (
    SUMX (
        fact_simulation_summary,
        fact_simulation_summary[stockout_probability]
            * RELATED ( dim_item[unit_cost] )
    ),
    SUMX ( fact_simulation_summary, RELATED ( dim_item[unit_cost] ) )
)
```

```dax
Expected Shortage Units =
SUM ( fact_simulation_summary[expected_shortage_units] )
```

```dax
Expected Fill Rate =
AVERAGE ( fact_simulation_summary[expected_fill_rate] )
```

```dax
Average Days of Supply =
AVERAGE ( fact_inventory_policy[days_of_supply] )
```

```dax
Safety Stock Value =
SUMX (
    fact_inventory_policy,
    fact_inventory_policy[safety_stock] * RELATED ( dim_item[unit_cost] )
)
```

```dax
High or Critical SKUs =
CALCULATE (
    DISTINCTCOUNT ( fact_simulation_summary[sku] ),
    fact_simulation_summary[risk_band] IN { "High", "Critical" }
)
```

```dax
Critical SKUs =
CALCULATE (
    DISTINCTCOUNT ( fact_simulation_summary[sku] ),
    fact_simulation_summary[risk_band] = "Critical"
)
```

## Scenario comparison

These measures assume the report compares one selected scenario with `baseline`.

```dax
Baseline Stockout Probability =
CALCULATE (
    [Average Stockout Probability],
    REMOVEFILTERS ( fact_simulation_summary[scenario] ),
    fact_simulation_summary[scenario] = "baseline"
)
```

```dax
Stockout Probability vs Baseline =
[Average Stockout Probability] - [Baseline Stockout Probability]
```

```dax
Baseline Order Value =
CALCULATE (
    [Recommended Order Value],
    REMOVEFILTERS ( fact_inventory_policy[scenario] ),
    fact_inventory_policy[scenario] = "baseline"
)
```

```dax
Order Value vs Baseline =
[Recommended Order Value] - [Baseline Order Value]
```

## Refresh and assumptions

```dax
Latest Refresh UTC =
MAX ( run_metadata[run_timestamp] )
```

```dax
Simulation Iterations =
MAX ( run_metadata[iterations] )
```

```dax
Simulation Seed =
MAX ( run_metadata[random_seed] )
```

```dax
Validation Warnings =
SUM ( run_metadata[warning_count] )
```

Format currency measures as currency, probabilities/fill rates as percentages, and quantities with an appropriate whole-number or one-decimal format. Keep scenario filters synchronized between the two fact tables; a shared scenario dimension is preferred for production use.

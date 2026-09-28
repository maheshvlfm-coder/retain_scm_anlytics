# Frozen formulas and simulation rules

These definitions are the cross-layer contract for Python, tests, exported columns, and Power BI labels. Quantities use units; demand is units/day; lead time is days.

## Symbols

- `OH`: on-hand quantity
- `OO`: open on-order quantity
- `BO`: backorder quantity
- `d`: average daily demand
- `σd`: standard deviation of daily demand
- `L`: average lead time in days
- `σL`: standard deviation of lead time in days
- `SL`: target service level, strictly between 0 and 1
- `z`: normal service factor, `scipy.stats.norm.ppf(SL)`
- `R`: inventory review period, default 7 days
- `H`: simulation horizon, fixed at 90 days

## Inventory position

```text
inventory_position = OH + OO - BO
```

## Combined safety stock

Demand and lead time are treated as independent:

```text
safety_stock = z × sqrt((L × σd²) + (d² × σL²))
```

Round safety stock up to a whole unit after calculation. Both variability terms remain active; do not substitute a demand-only or lead-time-only formula.

## Reorder point

```text
reorder_point = (d × L) + safety_stock
```

Round up to a whole unit for an operational quantity.

## Target stock

```text
target_stock = d × (R + L) + safety_stock
```

This is the order-up-to level covering the review period plus lead time. Round up to a whole unit. The fixed 90-day horizon applies to scenario simulation, not this replenishment formula.

## MOQ and order multiple

```text
raw_order_qty = max(0, target_stock - inventory_position)

if raw_order_qty = 0:
    final_order_qty = 0
else:
    moq_adjusted_qty = max(raw_order_qty, MOQ)
    final_order_qty = ceil(moq_adjusted_qty / order_multiple) × order_multiple
```

MOQ means minimum order quantity. The order multiple must be greater than zero. MOQ may be zero. Apply MOQ before rounding to the order multiple.

## Supporting metrics

```text
days_of_supply = on_hand_qty / average_daily_demand
recommended_order_value = final_order_qty × unit_cost
inventory_value = on_hand_qty × unit_cost
```

When average daily demand is zero, days of supply is blank rather than infinite.

## Scenario transformations

The only scenario identifiers are:

- `baseline`
- `demand_surge`
- `lead_time_delay`

`demand_surge` applies a 1.30 demand multiplier. `lead_time_delay` applies a 1.20 lead-time multiplier. Do not compound one scenario on another. Every scenario starts from the same resolved source/override values.

## Monte Carlo contract

- Horizon: exactly 90 daily periods
- Default iterations: 200
- Supported portfolio-quality run: 1000 iterations
- Seed: configurable integer, default 42
- Negative sampled demand is clipped to zero
- Sampled lead time is clipped to at least one day
- A trial stocks out when available inventory cannot satisfy demand at any point in the horizon
- `stockout_probability = stockout trials / iterations`
- `expected_shortage_units = mean(total unmet units per trial)`
- `expected_fill_rate = 1 - total unmet units / total demand`, bounded to `[0, 1]`

Implementation must define the replenishment receipt event consistently and test it at the lead-time boundary. Use a stable run identifier to join outputs.

## Risk bands

Risk uses stockout probability:

- Low: `0% <= p < 20%`
- Medium: `20% <= p < 40%`
- High: `40% <= p < 70%`
- Critical: `70% <= p <= 100%`

The machine-readable thresholds and colors are in `config/risk_bands.yaml`.

## Validation and rounding

- Reject negative inventory components, demand standard deviation, lead-time standard deviation, unit cost, or MOQ.
- Reject non-positive average lead time and order multiple.
- Reject service levels outside `(0, 1)`.
- Keep full precision during intermediate calculations.
- Round operational quantities up only at the formula boundaries stated above.
- Round currency only for presentation, not before aggregation.

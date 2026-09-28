# Sample data design

Use synthetic data only. A useful portfolio dataset has 20-50 SKUs, 3-5 categories, 4-8 suppliers, at least 180 days of daily demand, and enough purchase orders to estimate lead-time variability.

## Example item and snapshot

```csv
sku,item_name,category,supplier_id,unit_cost,moq,order_multiple
SKU-1001,Control Module,Controls,SUP-01,84.50,20,10
SKU-1002,Cooling Fan,Thermal,SUP-02,31.25,12,6
```

```csv
snapshot_date,sku,on_hand_qty,on_order_qty,backorder_qty
2026-09-28,SKU-1001,42,20,5
2026-09-28,SKU-1002,18,0,3
```

For `SKU-1001`, inventory position is `42 + 20 - 5 = 57`.

## Demand history

Use one row per calendar date and SKU. Include zero-demand days; omitting them inflates the average.

```csv
demand_date,sku,demand_qty
2026-09-26,SKU-1001,4
2026-09-27,SKU-1001,0
2026-09-28,SKU-1001,7
```

## Lead-time history

Use completed orders only when calculating actual lead time.

```csv
sku,supplier_id,order_date,receipt_date,lead_time_days
SKU-1001,SUP-01,2026-08-01,2026-08-12,11
SKU-1001,SUP-01,2026-08-20,2026-09-03,14
```

## Excel override workbook

Workbook: `inventory_overrides.xlsx`; worksheet: `overrides`.

```csv
sku,service_level,average_lead_time_days,demand_std_daily,lead_time_std_days,moq,order_multiple,active_flag,override_reason
SKU-1001,0.98,15,,,30,10,TRUE,Strategic item and supplier warning
SKU-1002,,,,,,,FALSE,
```

Blank values preserve calculated/database values. `active_flag=FALSE` means the row is ignored. Keep the raw override, effective value, and reason traceable in pipeline outputs or logs.

## Scenario demonstration

Choose a few SKUs that visibly react differently:

- a fast mover affected by `demand_surge`
- a long-lead imported item affected by `lead_time_delay`
- a high-cost slow mover that exposes the working-capital tradeoff
- an item whose MOQ materially increases the final recommendation

Use a fixed seed when capturing portfolio screenshots so dashboard results remain stable.

CREATE OR REPLACE VIEW retail_scm.v_inventory_position AS
WITH latest AS (
    SELECT DISTINCT ON (location_id, sku_id)
        snapshot_date,
        location_id,
        sku_id,
        on_hand_quantity,
        reserved_quantity,
        in_transit_quantity,
        backorder_quantity
    FROM retail_scm.fact_inventory_snapshot
    ORDER BY location_id, sku_id, snapshot_date DESC
),
open_orders AS (
    SELECT
        po.destination_location_id AS location_id,
        pol.sku_id,
        sum(pol.ordered_quantity - pol.received_quantity)::bigint AS open_order_quantity
    FROM retail_scm.fact_purchase_order po
    JOIN retail_scm.fact_purchase_order_line pol USING (purchase_order_id)
    WHERE po.status IN ('OPEN', 'PARTIALLY_RECEIVED')
    GROUP BY po.destination_location_id, pol.sku_id
)
SELECT
    i.snapshot_date,
    i.location_id,
    l.location_name,
    l.location_type,
    i.sku_id,
    p.sku_name,
    p.category,
    i.on_hand_quantity,
    i.reserved_quantity,
    i.on_hand_quantity - i.reserved_quantity AS available_quantity,
    i.in_transit_quantity,
    coalesce(o.open_order_quantity, 0) AS open_order_quantity,
    i.backorder_quantity,
    i.on_hand_quantity - i.reserved_quantity
        + i.in_transit_quantity
        + coalesce(o.open_order_quantity, 0)
        - i.backorder_quantity AS inventory_position
FROM latest i
JOIN retail_scm.dim_location l USING (location_id)
JOIN retail_scm.dim_product p USING (sku_id)
LEFT JOIN open_orders o USING (location_id, sku_id);

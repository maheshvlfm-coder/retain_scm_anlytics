BEGIN;

CREATE INDEX IF NOT EXISTS idx_demand_location_sku_date
    ON retail_scm.fact_demand (location_id, sku_id, demand_date);
CREATE INDEX IF NOT EXISTS idx_demand_promotion
    ON retail_scm.fact_demand (promotion_id) WHERE promotion_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_inventory_location_sku_date
    ON retail_scm.fact_inventory_snapshot (location_id, sku_id, snapshot_date DESC);
CREATE INDEX IF NOT EXISTS idx_po_supplier_order_date
    ON retail_scm.fact_purchase_order (supplier_id, order_date);
CREATE INDEX IF NOT EXISTS idx_po_destination_expected
    ON retail_scm.fact_purchase_order (destination_location_id, expected_date);
CREATE INDEX IF NOT EXISTS idx_po_line_sku
    ON retail_scm.fact_purchase_order_line (sku_id);
CREATE INDEX IF NOT EXISTS idx_shipment_lane_ship_date
    ON retail_scm.fact_shipment (lane_id, ship_date);
CREATE INDEX IF NOT EXISTS idx_shipment_arrival
    ON retail_scm.fact_shipment (actual_arrival_date)
    WHERE actual_arrival_date IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_shipment_po
    ON retail_scm.fact_shipment (purchase_order_id)
    WHERE purchase_order_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_shipment_line_sku
    ON retail_scm.fact_shipment_line (sku_id);
CREATE INDEX IF NOT EXISTS idx_promotion_sku_location_dates
    ON retail_scm.fact_promotion (sku_id, location_id, start_date, end_date);
CREATE INDEX IF NOT EXISTS idx_simulation_result_location_sku_date
    ON retail_scm.simulation_daily_result
       (simulation_run_id, location_id, sku_id, result_date);

COMMIT;

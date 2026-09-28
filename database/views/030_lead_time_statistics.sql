CREATE OR REPLACE VIEW retail_scm.v_lead_time_statistics AS
WITH shipment_totals AS (
    SELECT
        s.shipment_id,
        s.lane_id,
        s.ship_date,
        s.planned_arrival_date,
        s.actual_arrival_date,
        sum(sl.shipped_quantity) AS shipped_quantity,
        sum(sl.received_quantity) AS received_quantity
    FROM retail_scm.fact_shipment s
    JOIN retail_scm.fact_shipment_line sl USING (shipment_id)
    GROUP BY
        s.shipment_id, s.lane_id, s.ship_date,
        s.planned_arrival_date, s.actual_arrival_date
)
SELECT
    ln.lane_id,
    ln.origin_location_id,
    origin.location_name AS origin_name,
    ln.destination_location_id,
    destination.location_name AS destination_name,
    ln.nominal_lead_days,
    count(*) AS shipment_count,
    count(*) FILTER (WHERE st.actual_arrival_date IS NOT NULL) AS received_shipment_count,
    round(
        avg(st.actual_arrival_date - st.ship_date)
            FILTER (WHERE st.actual_arrival_date IS NOT NULL),
        2
    ) AS average_actual_lead_days,
    round(
        stddev_samp(st.actual_arrival_date - st.ship_date)
            FILTER (WHERE st.actual_arrival_date IS NOT NULL),
        2
    ) AS lead_time_stddev_days,
    round(
        avg(st.actual_arrival_date - st.planned_arrival_date)
            FILTER (WHERE st.actual_arrival_date IS NOT NULL),
        2
    ) AS average_delay_days,
    round(
        100.0 * count(*) FILTER (
            WHERE st.actual_arrival_date <= st.planned_arrival_date
        ) / nullif(count(*) FILTER (WHERE st.actual_arrival_date IS NOT NULL), 0),
        2
    ) AS on_time_pct,
    round(
        sum(st.received_quantity)::numeric / nullif(sum(st.shipped_quantity), 0),
        5
    ) AS quantity_fill_rate
FROM shipment_totals st
JOIN retail_scm.dim_lane ln USING (lane_id)
JOIN retail_scm.dim_location origin ON origin.location_id = ln.origin_location_id
JOIN retail_scm.dim_location destination
  ON destination.location_id = ln.destination_location_id
GROUP BY
    ln.lane_id, ln.origin_location_id, origin.location_name,
    ln.destination_location_id, destination.location_name,
    ln.nominal_lead_days;

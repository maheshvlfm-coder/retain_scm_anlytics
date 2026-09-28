CREATE OR REPLACE VIEW retail_scm.v_demand_statistics AS
WITH bounds AS (
    SELECT max(demand_date) AS max_date
    FROM retail_scm.fact_demand
)
SELECT
    d.location_id,
    l.location_name,
    d.sku_id,
    p.sku_name,
    p.category,
    count(*) AS observed_days,
    round(avg(d.demand_quantity), 3) AS mean_daily_demand,
    round(stddev_samp(d.demand_quantity), 3) AS demand_stddev,
    round(
        stddev_samp(d.demand_quantity) / nullif(avg(d.demand_quantity), 0),
        4
    ) AS coefficient_of_variation,
    round(100.0 * count(*) FILTER (WHERE d.demand_quantity = 0) / count(*), 2)
        AS zero_demand_pct,
    round(
        avg(d.demand_quantity) FILTER (WHERE d.demand_date > b.max_date - 30),
        3
    ) AS mean_daily_demand_30d,
    round(
        avg(d.demand_quantity) FILTER (WHERE d.demand_date > b.max_date - 90),
        3
    ) AS mean_daily_demand_90d,
    round(
        sum(d.fulfilled_quantity)::numeric / nullif(sum(d.demand_quantity), 0),
        5
    ) AS realized_fill_rate,
    sum(d.demand_quantity) AS total_demand,
    sum(d.lost_sales_quantity) AS total_lost_sales,
    count(*) FILTER (WHERE d.promotion_id IS NOT NULL) AS promotion_days
FROM retail_scm.fact_demand d
CROSS JOIN bounds b
JOIN retail_scm.dim_location l USING (location_id)
JOIN retail_scm.dim_product p USING (sku_id)
GROUP BY
    d.location_id, l.location_name, d.sku_id, p.sku_name, p.category;

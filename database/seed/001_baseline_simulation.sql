WITH inserted_run AS (
    INSERT INTO retail_scm.simulation_run (
        run_name,
        scenario_code,
        random_seed,
        horizon_start,
        horizon_end,
        status,
        parameters
    )
    SELECT
        'Pilot baseline',
        'BASELINE',
        20260928,
        DATE '2026-04-01',
        DATE '2026-09-27',
        'PENDING',
        '{"description":"Default pilot-network replenishment policy","review_period_days":7}'::jsonb
    WHERE NOT EXISTS (
        SELECT 1
        FROM retail_scm.simulation_run
        WHERE run_name = 'Pilot baseline' AND scenario_code = 'BASELINE'
    )
    RETURNING simulation_run_id
),
baseline_run AS (
    SELECT simulation_run_id FROM inserted_run
    UNION ALL
    SELECT simulation_run_id
    FROM retail_scm.simulation_run
    WHERE run_name = 'Pilot baseline' AND scenario_code = 'BASELINE'
    ORDER BY simulation_run_id
    LIMIT 1
)
INSERT INTO retail_scm.simulation_policy (
    simulation_run_id,
    location_id,
    sku_id,
    reorder_point,
    order_up_to_level,
    review_period_days,
    service_level
)
SELECT
    r.simulation_run_id,
    l.location_id,
    p.sku_id,
    greatest(1, round(14 * (p.unit_price / 10.0))::integer),
    greatest(2, round(28 * (p.unit_price / 10.0))::integer),
    7,
    p.default_service_level
FROM baseline_run r
CROSS JOIN retail_scm.dim_location l
CROSS JOIN retail_scm.dim_product p
WHERE l.location_type = 'STORE'
ON CONFLICT (simulation_run_id, location_id, sku_id) DO NOTHING;

BEGIN;

CREATE TABLE IF NOT EXISTS retail_scm.dim_date (
    date_key        integer PRIMARY KEY,
    calendar_date   date NOT NULL UNIQUE,
    day_of_week     smallint NOT NULL CHECK (day_of_week BETWEEN 1 AND 7),
    day_name        varchar(9) NOT NULL,
    week_of_year    smallint NOT NULL CHECK (week_of_year BETWEEN 1 AND 53),
    month_number    smallint NOT NULL CHECK (month_number BETWEEN 1 AND 12),
    month_name      varchar(9) NOT NULL,
    quarter_number  smallint NOT NULL CHECK (quarter_number BETWEEN 1 AND 4),
    year_number     smallint NOT NULL,
    is_weekend      boolean NOT NULL
);

CREATE TABLE IF NOT EXISTS retail_scm.dim_location (
    location_id      varchar(12) PRIMARY KEY,
    location_name    varchar(100) NOT NULL,
    location_type    retail_scm.location_type NOT NULL,
    city             varchar(80) NOT NULL,
    state_code       varchar(8) NOT NULL,
    country_code     char(2) NOT NULL DEFAULT 'IN',
    latitude         numeric(9,6),
    longitude        numeric(9,6),
    storage_capacity integer CHECK (storage_capacity IS NULL OR storage_capacity > 0),
    active            boolean NOT NULL DEFAULT true
);

CREATE TABLE IF NOT EXISTS retail_scm.dim_supplier (
    supplier_id        varchar(12) PRIMARY KEY,
    supplier_name      varchar(100) NOT NULL,
    location_id        varchar(12) NOT NULL UNIQUE
                       REFERENCES retail_scm.dim_location(location_id),
    default_lead_days  smallint NOT NULL CHECK (default_lead_days > 0),
    reliability_pct    numeric(5,2) NOT NULL CHECK (reliability_pct BETWEEN 0 AND 100),
    active             boolean NOT NULL DEFAULT true
);

CREATE TABLE IF NOT EXISTS retail_scm.dim_product (
    sku_id               varchar(20) PRIMARY KEY,
    sku_name             varchar(120) NOT NULL,
    category             varchar(60) NOT NULL,
    unit_cost            numeric(12,2) NOT NULL CHECK (unit_cost >= 0),
    unit_price           numeric(12,2) NOT NULL CHECK (unit_price >= unit_cost),
    units_per_case       integer NOT NULL CHECK (units_per_case > 0),
    shelf_life_days      integer CHECK (shelf_life_days IS NULL OR shelf_life_days > 0),
    default_service_level numeric(6,5) NOT NULL
                          CHECK (default_service_level > 0 AND default_service_level < 1),
    active               boolean NOT NULL DEFAULT true
);

CREATE TABLE IF NOT EXISTS retail_scm.dim_lane (
    lane_id             varchar(20) PRIMARY KEY,
    origin_location_id  varchar(12) NOT NULL REFERENCES retail_scm.dim_location(location_id),
    destination_location_id varchar(12) NOT NULL REFERENCES retail_scm.dim_location(location_id),
    transport_mode      varchar(20) NOT NULL,
    nominal_lead_days   smallint NOT NULL CHECK (nominal_lead_days > 0),
    lead_time_std_days  numeric(5,2) NOT NULL CHECK (lead_time_std_days >= 0),
    cost_per_case       numeric(10,2) NOT NULL CHECK (cost_per_case >= 0),
    min_order_cases     integer NOT NULL DEFAULT 1 CHECK (min_order_cases > 0),
    active              boolean NOT NULL DEFAULT true,
    CONSTRAINT lane_distinct_endpoints CHECK (origin_location_id <> destination_location_id),
    CONSTRAINT lane_route_unique UNIQUE (origin_location_id, destination_location_id)
);

COMMIT;

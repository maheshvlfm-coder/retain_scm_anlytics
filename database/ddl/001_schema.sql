BEGIN;

CREATE SCHEMA IF NOT EXISTS retail_scm;
COMMENT ON SCHEMA retail_scm IS 'Retail supply-chain planning, operations, and simulation data.';

DO $$ BEGIN
    CREATE TYPE retail_scm.location_type AS ENUM ('SUPPLIER', 'CENTRAL_DC', 'HUB', 'STORE');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;
DO $$ BEGIN
    CREATE TYPE retail_scm.order_status AS ENUM ('OPEN', 'PARTIALLY_RECEIVED', 'RECEIVED', 'CANCELLED');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;
DO $$ BEGIN
    CREATE TYPE retail_scm.shipment_status AS ENUM ('PLANNED', 'IN_TRANSIT', 'PARTIALLY_RECEIVED', 'RECEIVED', 'CANCELLED');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;
DO $$ BEGIN
    CREATE TYPE retail_scm.simulation_status AS ENUM ('PENDING', 'RUNNING', 'COMPLETED', 'FAILED');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

COMMIT;

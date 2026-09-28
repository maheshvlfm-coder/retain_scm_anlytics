# End-to-End Retail SCM Analytics

A beginner-friendly, fully local portfolio project for turning inventory, demand, supplier, and Excel override data into reproducible replenishment recommendations and Power BI dashboards.

## What this project demonstrates

- PostgreSQL data modeling on `localhost:5432`
- Excel-based business overrides
- A Python analytics and Monte Carlo pipeline
- Auditable CSV outputs for Power BI
- Inventory, service-risk, and replenishment KPIs

The repository includes the PostgreSQL model, reproducible sample-data generator, Excel templates, Python policy and simulation engine, tests, and Power BI reporting pack.

## Architecture

```text
PostgreSQL (master + transactions) ─┐
                                    ├─> Python pipeline ─> validated CSVs ─> Power BI
Excel override workbook ────────────┘          │
                                               └─> scenario simulation
                                                    (90 days, seeded Monte Carlo)
```

PostgreSQL is the system of record. Excel is only for controlled overrides such as service level, lead time, MOQ, order multiple, and scenario parameters. The pipeline applies overrides, calculates policy values, simulates scenarios, and exports flat CSVs for Power BI.

## Local Windows setup

### 1. Install PostgreSQL and pgAdmin

1. Download the Windows **EDB PostgreSQL installer** from <https://www.postgresql.org/download/windows/>.
2. Install PostgreSQL and pgAdmin 4.
3. Keep port `5432`; remember the password chosen for the `postgres` user.
4. Open pgAdmin, connect to the local server, and create a database named `retail_scm`.
5. Confirm the server is reachable at `localhost:5432`.

Detailed instructions are in [docs/windows_setup.md](docs/windows_setup.md).

### 2. Create a Python environment

PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` with the local PostgreSQL password. Never commit `.env`.

### 3. Configure the model

- `config/settings.yaml`: horizon, iterations, seed, paths, and defaults
- `config/scenarios.yaml`: baseline, demand surge, and lead-time delay
- `config/risk_bands.yaml`: service-risk classification
- `config/columns.yaml`: source and export column contract

The default simulation uses **200 iterations** for quick local runs. Increase it to **1000** for a more stable portfolio/dashboard refresh.

### 4. Generate data and run the pipeline

```powershell
python scripts/generate_sample_data.py
python scripts/initialize_database.py --check
python scripts/initialize_database.py --load-sample
python scripts/run_etl.py
python scripts/run_simulation.py --scenarios config/scenarios.yaml --runs 200
python scripts/run_full_pipeline.py --runs 200
python scripts/run_full_pipeline.py --runs 1000
python -m pytest
```

The optional `--dsn` argument on ETL/full-pipeline commands can point to the local PostgreSQL database. Without it, the starter pipeline can use generated sample input.

### 5. Connect Power BI

1. Run the pipeline to produce CSV files in the configured export folder.
2. In Power BI Desktop, choose **Get data > Text/CSV**.
3. Import the files described in [docs/data_contracts.md](docs/data_contracts.md).
4. Create relationships and measures using [powerbi/dashboard_build_guide.md](powerbi/dashboard_build_guide.md) and [powerbi/dax_measures.md](powerbi/dax_measures.md).
5. Set each query privacy level to **Local/Organizational** as appropriate.

## Frozen business formulas

The formulas use daily demand and lead time measured in days.

- **Inventory position** = on hand + on order - backorders
- **Combined safety stock** = service factor × √(average lead time × demand variance + average daily demand² × lead-time variance)
- **Reorder point (ROP)** = average daily demand × average lead time + safety stock
- **Target stock** = average daily demand × (review period + average lead time) + safety stock
- **Raw order quantity** = max(0, target stock - inventory position)
- **Final order quantity** applies MOQ first, then rounds up to the configured order multiple

Full definitions and edge cases are frozen in [docs/formulas.md](docs/formulas.md).

## Scenarios

- `baseline`: observed demand and lead-time behavior
- `demand_surge`: 1.30× demand
- `lead_time_delay`: 1.20× lead time

Every scenario uses a 90-day horizon. Monte Carlo output is reproducible for the same input, iteration count, and seed.

## Included sample data

The fixed-seed generator creates 2 suppliers, 1 central DC, 2 regional hubs, 4 stores, 20 SKUs, 16 lanes, and 180 days of demand, inventory, orders, promotions, and shipments. It also creates controlled Excel overrides and intentionally invalid rows for demonstrating validation.

See [docs/sample_data.md](docs/sample_data.md) for a concrete workbook and CSV example.

## Core KPIs

- Inventory value
- Inventory position
- Recommended order quantity and value
- Items below reorder point
- Expected stockout probability
- Expected shortage units
- Fill rate / service attainment
- Days of supply
- Safety-stock investment
- Risk-band distribution
- Scenario variance versus baseline

## Dashboard pages

1. **Executive Overview** — KPI cards, risk mix, exposure, and recommended spend
2. **Network Inventory Health** — on-hand versus safety stock, days of supply, and health status
3. **Scenario Comparison** — baseline versus demand surge and lead-time delay
4. **Replenishment Recommendations** — inventory position, ROP, adjusted quantity, risk, and reason

## Portfolio narrative

“I built a local inventory decision-support workflow that combines governed PostgreSQL data with business-owned Excel overrides. A seeded Python Monte Carlo model evaluates demand and lead-time uncertainty over 90 days, converts policy constraints such as MOQ and order multiples into practical purchase recommendations, and publishes audit-friendly CSVs to Power BI. The dashboard helps leaders compare service risk, working capital, and scenario sensitivity while preserving traceability from KPI to SKU.”

## Project documentation

- [Windows setup](docs/windows_setup.md)
- [Architecture and processing flow](docs/architecture.md)
- [Frozen formulas](docs/formulas.md)
- [Data contracts](docs/data_contracts.md)
- [Sample data design](docs/sample_data.md)
- [Power BI data dictionary](powerbi/data_dictionary.csv)
- [DAX measures](powerbi/dax_measures.md)
- [Dashboard build guide](powerbi/dashboard_build_guide.md)

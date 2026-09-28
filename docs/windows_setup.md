# Fully local Windows setup

## Prerequisites

- Windows 10 or 11
- Administrator permission to install PostgreSQL
- Python 3.11 or newer (64-bit)
- Power BI Desktop
- Microsoft Excel

## PostgreSQL with the EDB installer

1. Go to <https://www.postgresql.org/download/windows/> and select the EDB installer.
2. Install PostgreSQL Server, pgAdmin 4, and command-line tools.
3. Accept the default installation and data folders unless your organization requires another drive.
4. Set a password for the `postgres` superuser and store it securely.
5. Keep the default port `5432` and finish the installation. Stack Builder is optional.

## Create the local database in pgAdmin

1. Start **pgAdmin 4** from the Windows Start menu.
2. Expand **Servers > PostgreSQL** and enter the password chosen during installation.
3. Right-click **Databases**, choose **Create > Database**, and enter `retail_scm`.
4. Keep owner `postgres` for this local learning project and save.
5. Open **Tools > Query Tool** against the new database and run:

```sql
SELECT current_database(), current_user, version();
```

The database should report `retail_scm`. The local connection values are:

```text
Host: localhost
Port: 5432
Database: retail_scm
User: postgres
```

If connection fails, confirm the Windows service named similar to `postgresql-x64-*` is running and that another application is not using port 5432.

## Python environment

Open PowerShell in the project folder:

```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env`, replacing the placeholder password. Validate installed packages:

```powershell
python -c "import pandas, numpy, openpyxl, yaml, psycopg2, scipy; print('Dependencies OK')"
python -m pytest
```

## Excel overrides

The generated override templates are `data/raw/product_overrides.xlsx` and `data/raw/lane_overrides.xlsx`. Blank optional cells mean “use the calculated/database value”; they do not mean zero.

Recommended controls:

- format `sku` as text
- restrict `service_level` to values greater than 0 and less than 1
- restrict quantity/variability fields to non-negative values
- require `override_reason` when any value is overridden
- close the workbook before running the pipeline

## Power BI Desktop

Install Power BI Desktop from Microsoft. After the pipeline has generated CSVs:

1. Select **Get data > Text/CSV**.
2. Load the item, policy, simulation, and run metadata exports.
3. Set data types before creating relationships.
4. Follow the dashboard build guide in `powerbi/`.

Power BI connects to generated local CSVs, not directly to `.env` or the override workbook. This keeps the dashboard layer simple and auditable.

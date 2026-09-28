import csv
import json

from retail_scm.ingestion import DataValidator, DatabaseExtractor
from retail_scm.output import PowerBIOutputBuilder
from retail_scm.simulation import ScenarioManager
from run_deterministic import run as run_deterministic
from run_full_pipeline import run as run_pipeline


def test_validation_and_error_csv(tmp_path):
    valid, errors = DataValidator().validate([
        {"sku": "A", "location": "X", "date": "2026-01-01", "demand": "2"},
        {"sku": "", "location": "X", "date": "2026-01-02", "demand": "-1"},
    ])
    assert valid[0]["demand"] == 2
    assert {error["field"] for error in errors} == {"sku", "demand"}
    path = DataValidator.write_errors(errors, tmp_path / "validation_errors.csv")
    assert path.exists()
    assert len(list(csv.DictReader(path.open()))) == 2


def test_database_extractor_csv_fallback(tmp_path):
    source = DatabaseExtractor.write_generated_sample(
        tmp_path / "sample.csv", [{"sku": "A", "demand": 1}]
    )
    assert DatabaseExtractor().extract("unused", source) == [{"sku": "A", "demand": "1"}]


def test_json_compatible_yaml_scenarios(tmp_path):
    path = tmp_path / "scenarios.yaml"
    path.write_text(json.dumps({"scenarios": {"delay": {"lead_time_delay": 5}}}))
    assert ScenarioManager.from_yaml(path).get("delay")["lead_time_delay"] == 5


def test_powerbi_star_outputs(tmp_path):
    files = PowerBIOutputBuilder().build(
        tmp_path,
        [{"day": 1, "scenario": "base", "sales": 2}],
        [{"scenario": "base", "fill_rate": 1}],
        [{"scenario": "base", "recommendation": "Monitor"}],
    )
    assert set(files) == {"fact_inventory", "dim_day", "dim_scenario", "kpi_summary", "recommendations"}
    assert all(path.exists() for path in files.values())


def test_full_pipeline_creates_required_outputs(tmp_path):
    run_pipeline(tmp_path, runs=1)
    assert (tmp_path / "etl" / "validation_errors.csv").exists()
    assert (tmp_path / "powerbi" / "kpi_summary.csv").exists()
    assert (tmp_path / "powerbi" / "fact_inventory_daily.csv").exists()
    assert (tmp_path / "powerbi" / "recommendations.csv").exists()
    assert (tmp_path / "powerbi" / "fact_inventory_policy.csv").exists()
    assert (tmp_path / "powerbi" / "fact_simulation_summary.csv").exists()
    assert (tmp_path / "powerbi" / "dim_item.csv").exists()
    assert (tmp_path / "powerbi" / "dim_location.csv").exists()
    assert (tmp_path / "powerbi" / "run_metadata.csv").exists()
    assert len(list(csv.DictReader((tmp_path / "powerbi" / "fact_inventory_daily.csv").open()))) == 270


def test_deterministic_baseline_reconciles(tmp_path):
    output = run_deterministic(tmp_path / "deterministic.csv", days=10)
    rows = list(csv.DictReader(output.open()))
    assert len(rows) == 10
    for row in rows:
        assert float(row["ending_inventory"]) == (
            float(row["beginning_inventory"])
            + float(row["receipts"])
            - float(row["sales"])
        )

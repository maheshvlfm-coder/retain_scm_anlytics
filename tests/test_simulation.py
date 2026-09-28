import pytest

from retail_scm.analytics import bullwhip_ratio, financial_metrics, service_metrics
from retail_scm.inventory import ReplenishmentEngine
from retail_scm.simulation import DailyEventEngine, DemandGenerator, LeadTimeGenerator, MonteCarloRunner


def test_seeded_generators_are_repeatable_and_nonnegative():
    assert DemandGenerator(7).poisson(10, 20) == DemandGenerator(7).poisson(10, 20)
    lead_times = LeadTimeGenerator(7).normal(1, 10, 100)
    assert lead_times == LeadTimeGenerator(7).normal(1, 10, 100)
    assert min(lead_times) >= 1


def test_empirical_demand_and_lead_time():
    assert set(DemandGenerator(1).empirical([2, 4], 20)) <= {2, 4}
    assert set(LeadTimeGenerator(1).empirical([0, 2], 20, multiplier=1.2)) <= {1, 2}


def test_daily_sequence_lost_sales_backorders_and_reconciliation():
    policy = ReplenishmentEngine(10, 20, 0, 1)
    rows = DailyEventEngine(policy).run(
        demand=[8, 8, 8], lead_times=[1, 1, 1], initial_on_hand=5, supplier_availability=4
    )
    assert rows[0]["lost_sales"] == 3
    assert rows[0]["upstream_backorders"] == 16
    for row in rows:
        assert row["ending_inventory"] == pytest.approx(
            row["beginning_inventory"] + row["receipts"] - row["sales"]
        )
        assert row["ending_inventory"] >= 0


def test_zero_lead_time_is_clipped_to_one_day():
    rows = DailyEventEngine(ReplenishmentEngine(10, 20)).run([1], [0], 2)
    assert rows[0]["receipts"] == 0
    assert rows[0]["ending_inventory"] == 1


def test_monte_carlo_defaults_to_ninety_days():
    runner = MonteCarloRunner(DailyEventEngine(ReplenishmentEngine(30, 70)), seed=3)
    result = runner.run(runs=2)
    assert len(result["daily_results"]) == 180
    assert result["summary"]["days"] == 90
    assert 0 <= result["summary"]["fill_rate"] <= 1


def test_analytics_metrics():
    rows = [{"demand": 10, "sales": 8, "lost_sales": 2, "ending_inventory": 5}]
    assert service_metrics(rows)["fill_rate"] == 0.8
    assert financial_metrics(rows, 2, 5)["gross_contribution"] == 24
    assert bullwhip_ratio([0, 4], [1, 3]) == 4

import math

import pytest

from retail_scm.inventory import (
    ReplenishmentEngine,
    combined_variability_safety_stock,
    order_quantity,
    proportional_allocation,
    reorder_point,
    target_level,
)
from retail_scm.transformation.demand_features import demand_features
from retail_scm.transformation.inventory_features import inventory_position


def test_combined_variability_safety_stock():
    actual = combined_variability_safety_stock(10, 2, 4, 1, 0.95)
    expected = 1.6448536269514722 * math.sqrt(4 * 4 + 100)
    assert actual == pytest.approx(expected)


def test_reorder_and_target_levels():
    assert reorder_point(10, 3, 20) == 50
    assert target_level(10, 7, 3, 20) == 120


def test_inventory_position_and_constraints():
    assert inventory_position(20, 15, 5) == 30
    assert order_quantity(31, 100, moq=20, order_multiple=12) == 72
    assert order_quantity(100, 100, moq=20, order_multiple=12) == 0


def test_replenishment_trigger():
    policy = ReplenishmentEngine(50, 100, 20, 10)
    assert policy.recommend(51) == 0
    assert policy.recommend(45, on_order=0) == 60


def test_proportional_allocation_conserves_stock():
    result = proportional_allocation(60, {"a": 50, "b": 100})
    assert result == {"a": 20, "b": 40}
    assert sum(result.values()) == 60


def test_demand_features_are_nonnegative():
    result = demand_features([1, -2, 5])
    assert result["total_demand"] == 6
    assert result["mean_demand"] == 2


def test_invalid_policy_inputs():
    with pytest.raises(ValueError):
        combined_variability_safety_stock(1, 1, 1, service_level=1)
    with pytest.raises(ValueError):
        order_quantity(0, 10, order_multiple=0)

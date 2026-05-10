import math

import pytest

from engine.braking_core import BrakingEngine
from engine.algorithms.base import RiskLevel
from engine.vehicle_params import BrakingParams, RoadCondition


@pytest.mark.parametrize("algorithm_name", ["classic", "weighted", "segmented"])
def test_each_algorithm_returns_valid_braking_result(algorithm_name: str) -> None:
    engine = BrakingEngine()
    result = engine.calculate(
        algorithm_name,
        BrakingParams(
            velocity=70,
            road_condition=RoadCondition.WET_ASPHALT,
            obstacle_distance=90,
        ),
    )

    assert math.isfinite(result.safe_braking_distance)
    assert math.isfinite(result.reaction_distance)
    assert math.isfinite(result.braking_distance)
    assert math.isfinite(result.deceleration)
    assert math.isfinite(result.stop_time)
    assert result.safe_braking_distance >= 0
    assert result.reaction_distance >= 0
    assert result.braking_distance >= 0
    assert result.deceleration >= 0
    assert result.stop_time >= 0
    assert result.risk_level in {
        RiskLevel.SAFE,
        RiskLevel.WARNING,
        RiskLevel.DANGER,
        RiskLevel.COLLISION,
    }


def test_engine_compare_returns_all_default_algorithms() -> None:
    engine = BrakingEngine()
    comparison = engine.compare(
        BrakingParams(velocity=50, road_condition=RoadCondition.DRY_ASPHALT)
    )
    assert set(comparison.keys()) == {"classic", "weighted", "segmented"}

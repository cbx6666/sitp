from engine.algorithms.base import RiskLevel
from engine.algorithms.classic import ClassicBrakingAlgorithm
from engine.vehicle_params import BrakingParams, RoadCondition


algorithm = ClassicBrakingAlgorithm()


def test_dry_asphalt_50kmh_braking_distance_range() -> None:
    params = BrakingParams(velocity=50, road_condition=RoadCondition.DRY_ASPHALT)
    result = algorithm.calculate(params)
    assert 12 <= result.braking_distance <= 15


def test_ice_braking_distance_is_much_longer_than_dry() -> None:
    dry = algorithm.calculate(BrakingParams(velocity=30, road_condition=RoadCondition.DRY_ASPHALT))
    ice = algorithm.calculate(BrakingParams(velocity=30, road_condition=RoadCondition.ICE))
    assert ice.braking_distance > dry.braking_distance * 3


def test_downhill_braking_distance_is_longer_than_flat() -> None:
    flat = algorithm.calculate(
        BrakingParams(velocity=60, road_condition=RoadCondition.WET_ASPHALT, slope=0)
    )
    downhill = algorithm.calculate(
        BrakingParams(velocity=60, road_condition=RoadCondition.WET_ASPHALT, slope=-10)
    )
    assert downhill.braking_distance > flat.braking_distance


def test_high_speed_collision_is_detected() -> None:
    result = algorithm.calculate(
        BrakingParams(
            velocity=120,
            road_condition=RoadCondition.DRY_ASPHALT,
            obstacle_distance=20,
        )
    )
    assert result.collision is True
    assert result.risk_level == RiskLevel.COLLISION

from __future__ import annotations

from functools import lru_cache
from typing import Any

from engine.algorithms.base import clamp
from engine.utils import load_json_config
from engine.vehicle_params import BrakingParams, Weather


@lru_cache(maxsize=1)
def get_road_conditions_config() -> dict[str, Any]:
    return load_json_config("road_surfaces.json")


@lru_cache(maxsize=1)
def get_tire_types_config() -> dict[str, Any]:
    return load_json_config("tire_types.json")


def _weather_factor(weather: Weather) -> float:
    return {
        Weather.CLEAR: 1.0,
        Weather.LIGHT_RAIN: 0.96,
        Weather.HEAVY_RAIN: 0.88,
        Weather.FOG: 0.99,
        Weather.SNOW: 0.82,
        Weather.BLIZZARD: 0.72,
    }[weather]


def _temperature_factor(temperature: float) -> float:
    if temperature < -10:
        return 0.80
    if temperature < 0:
        return 0.86
    if temperature > 40:
        return 0.90
    if temperature > 30:
        return 0.96
    return 1.0


def _wear_factor(tire_wear: float) -> float:
    if tire_wear >= 80:
        return 0.70
    if tire_wear >= 50:
        return 0.85
    if tire_wear >= 30:
        return 0.93
    return 1.0 - (tire_wear / 100.0) * 0.05


def _abs_factor(has_abs: bool) -> float:
    return 1.05 if has_abs else 0.95


def compute_friction_breakdown(params: BrakingParams) -> dict[str, float]:
    roads = get_road_conditions_config()
    tires = get_tire_types_config()

    road_profile = roads[params.road_condition.value]
    tire_profile = tires[params.tire_type.value]

    base_mu = float(road_profile["base_mu"])
    tire_factor = float(tire_profile["road_factors"].get(params.road_condition.value, 1.0))
    weather_factor = _weather_factor(params.weather)
    temperature_factor = _temperature_factor(params.temperature)
    wear_factor = _wear_factor(params.tire_wear)
    abs_factor = _abs_factor(params.has_abs)

    return {
        "base_mu": base_mu,
        "tire_factor": tire_factor,
        "weather_factor": weather_factor,
        "temperature_factor": temperature_factor,
        "wear_factor": wear_factor,
        "abs_factor": abs_factor,
    }


def compute_friction(params: BrakingParams) -> float:
    breakdown = compute_friction_breakdown(params)
    mu = (
        breakdown["base_mu"]
        * breakdown["tire_factor"]
        * breakdown["weather_factor"]
        * breakdown["temperature_factor"]
        * breakdown["wear_factor"]
        * breakdown["abs_factor"]
    )
    return clamp(mu, 0.01, 0.95)

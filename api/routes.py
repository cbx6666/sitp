from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from engine.braking_core import BrakingEngine
from engine.road_conditions import get_road_conditions_config, get_tire_types_config
from engine.utils import load_json_config, load_scenario
from engine.vehicle_params import BrakingParams, RoadCondition, TireType, Weather


router = APIRouter()
ENGINE = BrakingEngine()


WEATHER_LABELS = {
    Weather.CLEAR.value: "晴天",
    Weather.LIGHT_RAIN.value: "小雨",
    Weather.HEAVY_RAIN.value: "大雨",
    Weather.FOG.value: "雾天",
    Weather.SNOW.value: "降雪",
    Weather.BLIZZARD.value: "暴雪",
}


class CalculationRequest(BaseModel):
    algorithm: str = Field(default="classic")
    params: dict[str, Any]


class CompareRequest(BaseModel):
    params: dict[str, Any]


class BatchTestRequest(BaseModel):
    algorithms: list[str] | None = None
    scenarios: list[str] | None = None


def _build_params(payload: dict[str, Any]) -> BrakingParams:
    try:
        return BrakingParams.from_dict(payload)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Invalid params payload: {exc}") from exc


def _serialize_scenarios() -> list[dict[str, Any]]:
    scenarios = load_json_config("scenarios.json")
    return [
        {
            "key": key,
            "name": value.get("name", key),
            "name_zh": value.get("name_zh", key),
            "description": value.get("description", ""),
            "params": value.get("params", {}),
        }
        for key, value in scenarios.items()
    ]


@router.get("/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "algorithms": ENGINE.list_algorithms()}


@router.get("/params/schema")
def params_schema() -> dict[str, Any]:
    roads = get_road_conditions_config()
    tires = get_tire_types_config()

    return {
        "algorithms": ENGINE.list_algorithms(),
        "defaults": BrakingParams().to_dict(),
        "ranges": {
            "velocity": {"min": 0, "max": 200, "step": 1},
            "slope": {"min": -30, "max": 30, "step": 0.5},
            "tire_wear": {"min": 0, "max": 100, "step": 1},
            "reaction_time": {"min": 0.05, "max": 2.0, "step": 0.01},
            "mass": {"min": 800, "max": 5000, "step": 50},
            "load": {"min": 0, "max": 3000, "step": 10},
            "temperature": {"min": -20, "max": 50, "step": 1},
            "visibility": {"min": 10, "max": 1000, "step": 10},
            "obstacle_distance": {"min": 5, "max": 200, "step": 1},
            "safety_margin": {"min": 0, "max": 10, "step": 0.5},
        },
        "options": {
            "road_condition": [
                {"value": key, "label": value["name_zh"]} for key, value in roads.items()
            ],
            "tire_type": [
                {"value": key, "label": value["name_zh"]} for key, value in tires.items()
            ],
            "weather": [
                {"value": weather.value, "label": WEATHER_LABELS[weather.value]} for weather in Weather
            ],
        },
    }


@router.post("/calculate")
def calculate(request: CalculationRequest) -> dict[str, Any]:
    params = _build_params(request.params)
    try:
        result = ENGINE.calculate(request.algorithm, params)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "algorithm": request.algorithm,
        "params": params.to_dict(),
        "result": result.to_dict(),
    }


@router.post("/compare")
def compare(request: CompareRequest) -> dict[str, Any]:
    params = _build_params(request.params)
    comparison = ENGINE.compare(params)
    return {
        "params": params.to_dict(),
        "results": {name: result.to_dict() for name, result in comparison.items()},
    }


@router.get("/scenarios")
def scenarios() -> dict[str, Any]:
    return {"items": _serialize_scenarios()}


@router.get("/road-conditions")
def road_conditions() -> dict[str, Any]:
    return {"items": get_road_conditions_config()}


@router.get("/tire-types")
def tire_types() -> dict[str, Any]:
    return {"items": get_tire_types_config()}


@router.post("/batch-test")
def batch_test(request: BatchTestRequest) -> dict[str, Any]:
    scenario_config = load_json_config("scenarios.json")
    algorithms = request.algorithms or ENGINE.list_algorithms()
    scenario_names = request.scenarios or list(scenario_config.keys())

    invalid_algorithms = [name for name in algorithms if name not in ENGINE.list_algorithms()]
    invalid_scenarios = [name for name in scenario_names if name not in scenario_config]
    if invalid_algorithms:
        raise HTTPException(status_code=404, detail=f"Unknown algorithms: {invalid_algorithms}")
    if invalid_scenarios:
        raise HTTPException(status_code=404, detail=f"Unknown scenarios: {invalid_scenarios}")

    rows = []
    for scenario_name in scenario_names:
        params = load_scenario(scenario_name)
        results = {
            algorithm: ENGINE.calculate(algorithm, params).to_dict() for algorithm in algorithms
        }
        scenario = scenario_config[scenario_name]
        rows.append(
            {
                "scenario": scenario_name,
                "name": scenario.get("name_zh", scenario_name),
                "description": scenario.get("description", ""),
                "params": params.to_dict(),
                "results": results,
            }
        )

    return {"algorithms": algorithms, "rows": rows}

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from engine.vehicle_params import BrakingParams


CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"


def load_json_config(filename: str) -> Any:
    config_path = CONFIG_DIR / filename
    with config_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def load_scenario(scenario_name: str) -> BrakingParams:
    scenarios = load_json_config("scenarios.json")
    if scenario_name in scenarios:
        return BrakingParams.from_dict(scenarios[scenario_name]["params"])

    for key, scenario in scenarios.items():
        if scenario.get("name_zh") == scenario_name or scenario.get("name") == scenario_name:
            return BrakingParams.from_dict(scenario["params"])

    raise KeyError(f"Unknown scenario: {scenario_name}")

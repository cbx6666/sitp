from __future__ import annotations

from engine.algorithms.base import BrakingAlgorithm, BrakingResult, solve_constant_deceleration
from engine.road_conditions import compute_friction
from engine.vehicle_params import BrakingParams


class ClassicBrakingAlgorithm(BrakingAlgorithm):
    def name(self) -> str:
        return "classic"

    def calculate(self, params: BrakingParams) -> BrakingResult:
        mu = compute_friction(params)
        return solve_constant_deceleration(params, mu)

from __future__ import annotations

from engine.algorithms.base import BrakingAlgorithm, BrakingResult, clamp, solve_constant_deceleration
from engine.road_conditions import compute_friction_breakdown
from engine.vehicle_params import BrakingParams


class WeightedBrakingAlgorithm(BrakingAlgorithm):
    LOW_SPEED_WEIGHTS = {
        "road": 0.30,
        "tire": 0.16,
        "weather": 0.10,
        "temperature": 0.06,
        "wear": 0.08,
        "abs": 0.30,
    }
    MID_SPEED_WEIGHTS = {
        "road": 0.36,
        "tire": 0.20,
        "weather": 0.12,
        "temperature": 0.06,
        "wear": 0.10,
        "abs": 0.16,
    }
    HIGH_SPEED_WEIGHTS = {
        "road": 0.40,
        "tire": 0.24,
        "weather": 0.14,
        "temperature": 0.05,
        "wear": 0.07,
        "abs": 0.10,
    }

    def name(self) -> str:
        return "weighted"

    def _weights_for_speed(self, velocity: float) -> dict[str, float]:
        if velocity < 40:
            return self.LOW_SPEED_WEIGHTS
        if velocity < 90:
            return self.MID_SPEED_WEIGHTS
        return self.HIGH_SPEED_WEIGHTS

    def calculate(self, params: BrakingParams) -> BrakingResult:
        breakdown = compute_friction_breakdown(params)
        normalized = {
            "road": clamp(breakdown["base_mu"] / 0.8, 0.08, 1.00),
            "tire": clamp(breakdown["tire_factor"], 0.10, 1.10),
            "weather": clamp(breakdown["weather_factor"], 0.10, 1.05),
            "temperature": clamp(breakdown["temperature_factor"], 0.10, 1.00),
            "wear": clamp(breakdown["wear_factor"], 0.10, 1.00),
            "abs": clamp(breakdown["abs_factor"], 0.90, 1.05),
        }
        weights = self._weights_for_speed(params.velocity)
        weighted_score = sum(normalized[key] * weights[key] for key in weights)
        mu = clamp(0.8 * weighted_score, 0.01, 0.92)

        if params.velocity >= 100:
            mu *= 0.94
        elif params.velocity >= 70:
            mu *= 0.97

        return solve_constant_deceleration(params, clamp(mu, 0.01, 0.92))

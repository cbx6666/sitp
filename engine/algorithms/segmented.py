from __future__ import annotations

from engine.algorithms.base import (
    BrakingAlgorithm,
    BrakingResult,
    build_result,
    compute_effective_deceleration,
    compute_effective_reaction_time,
)
from engine.road_conditions import compute_friction
from engine.vehicle_params import BrakingParams


class SegmentedBrakingAlgorithm(BrakingAlgorithm):
    def name(self) -> str:
        return "segmented"

    def calculate(self, params: BrakingParams) -> BrakingResult:
        v_initial = max(0.0, params.velocity) / 3.6
        if v_initial <= 0:
            return build_result(params, 0.0, 0.0, 0.0, 0.0)

        reaction_time = compute_effective_reaction_time(params)
        reaction_distance = v_initial * reaction_time
        target_deceleration = compute_effective_deceleration(params, compute_friction(params))

        dt = 0.01
        time_elapsed = 0.0
        distance = 0.0
        velocity = v_initial

        while velocity > 0:
            if time_elapsed < 0.20:
                stage_factor = 0.8 * (time_elapsed / 0.20)
            elif velocity * 3.6 < 5:
                stage_factor = 0.85
            elif velocity * 3.6 > 80:
                stage_factor = 0.96
            else:
                stage_factor = 1.0

            deceleration = target_deceleration * stage_factor
            step_distance = max(velocity * dt - 0.5 * deceleration * dt * dt, 0.0)
            distance += step_distance
            velocity = max(0.0, velocity - deceleration * dt)
            time_elapsed += dt

            if time_elapsed > 120:
                break

        average_deceleration = v_initial / time_elapsed if time_elapsed > 0 else 0.0
        stop_time = reaction_time + time_elapsed
        return build_result(
            params,
            reaction_distance,
            distance,
            average_deceleration,
            stop_time,
        )

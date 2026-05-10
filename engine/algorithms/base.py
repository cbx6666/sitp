from __future__ import annotations

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from engine.vehicle_params import BrakingParams


G = 9.81


class RiskLevel(str, Enum):
    SAFE = "safe"
    WARNING = "warning"
    DANGER = "danger"
    COLLISION = "collision"


@dataclass
class BrakingResult:
    safe_braking_distance: float
    reaction_distance: float
    braking_distance: float
    deceleration: float
    stop_time: float
    collision: bool
    risk_level: RiskLevel

    def to_dict(self) -> dict[str, Any]:
        return {
            "safe_braking_distance": self.safe_braking_distance,
            "reaction_distance": self.reaction_distance,
            "braking_distance": self.braking_distance,
            "deceleration": self.deceleration,
            "stop_time": self.stop_time,
            "collision": self.collision,
            "risk_level": self.risk_level.value,
        }


class BrakingAlgorithm(ABC):
    @abstractmethod
    def calculate(self, params: "BrakingParams") -> BrakingResult:
        raise NotImplementedError

    @abstractmethod
    def name(self) -> str:
        raise NotImplementedError


def clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, value))


def compute_effective_reaction_time(params: "BrakingParams") -> float:
    visibility = float(params.visibility)
    visibility_factor = 1.0
    if visibility < 80:
        visibility_factor = 1.40
    elif visibility < 150:
        visibility_factor = 1.25
    elif visibility < 300:
        visibility_factor = 1.10
    return max(0.05, params.reaction_time * visibility_factor)


def compute_mass_factor(params: "BrakingParams") -> float:
    total_mass = max(500.0, params.mass + params.load)
    return clamp(1.0 - ((total_mass - 1500.0) / 12000.0), 0.82, 1.05)


def compute_effective_deceleration(
    params: "BrakingParams",
    mu: float,
    efficiency_factor: float = 1.0,
) -> float:
    slope_component = math.sin(math.atan(abs(params.slope) / 100.0))
    effective_mu = mu - slope_component if params.slope < 0 else mu + slope_component
    effective_mu = clamp(effective_mu, 0.01, 1.20)
    return max(0.1, G * effective_mu * compute_mass_factor(params) * efficiency_factor)


def assess_risk(stopping_distance: float, obstacle_distance: float) -> tuple[bool, RiskLevel]:
    obstacle_distance = max(0.0, obstacle_distance)
    if obstacle_distance <= 0:
        return True, RiskLevel.COLLISION
    if stopping_distance >= obstacle_distance:
        return True, RiskLevel.COLLISION

    ratio = stopping_distance / obstacle_distance
    if ratio >= 0.85:
        return False, RiskLevel.DANGER
    if ratio >= 0.60:
        return False, RiskLevel.WARNING
    return False, RiskLevel.SAFE


def build_result(
    params: "BrakingParams",
    reaction_distance: float,
    braking_distance: float,
    deceleration: float,
    stop_time: float,
) -> BrakingResult:
    total_distance = max(0.0, reaction_distance) + max(0.0, braking_distance) + params.safety_margin
    collision, risk_level = assess_risk(total_distance, params.obstacle_distance)
    return BrakingResult(
        safe_braking_distance=round(total_distance, 2),
        reaction_distance=round(max(0.0, reaction_distance), 2),
        braking_distance=round(max(0.0, braking_distance), 2),
        deceleration=round(max(0.0, deceleration), 2),
        stop_time=round(max(0.0, stop_time), 2),
        collision=collision,
        risk_level=risk_level,
    )


def solve_constant_deceleration(
    params: "BrakingParams",
    mu: float,
    efficiency_factor: float = 1.0,
) -> BrakingResult:
    v_ms = max(0.0, params.velocity) / 3.6
    if v_ms <= 0:
        return build_result(params, 0.0, 0.0, 0.0, 0.0)

    reaction_time = compute_effective_reaction_time(params)
    reaction_distance = v_ms * reaction_time
    deceleration = compute_effective_deceleration(params, mu, efficiency_factor=efficiency_factor)
    braking_distance = (v_ms**2) / (2.0 * deceleration)
    stop_time = reaction_time + (v_ms / deceleration)
    return build_result(params, reaction_distance, braking_distance, deceleration, stop_time)

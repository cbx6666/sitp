from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from typing import Any


class RoadCondition(str, Enum):
    DRY_ASPHALT = "dry_asphalt"
    WET_ASPHALT = "wet_asphalt"
    WATER = "water"
    ICE = "ice"
    SNOW = "snow"
    GRAVEL = "gravel"
    MUD = "mud"


class TireType(str, Enum):
    SUMMER = "summer"
    WINTER = "winter"
    ALL_SEASON = "all_season"
    TRACK = "track"


class Weather(str, Enum):
    CLEAR = "clear"
    LIGHT_RAIN = "light_rain"
    HEAVY_RAIN = "heavy_rain"
    FOG = "fog"
    SNOW = "snow"
    BLIZZARD = "blizzard"


@dataclass
class BrakingParams:
    velocity: float = 50.0
    road_condition: RoadCondition = RoadCondition.DRY_ASPHALT
    slope: float = 0.0
    tire_type: TireType = TireType.ALL_SEASON
    tire_wear: float = 0.0
    reaction_time: float = 0.3
    mass: float = 1500.0
    load: float = 0.0
    has_abs: bool = True
    weather: Weather = Weather.CLEAR
    temperature: float = 20.0
    visibility: float = 500.0
    obstacle_distance: float = 50.0
    safety_margin: float = 2.0

    def __post_init__(self) -> None:
        self.road_condition = (
            self.road_condition
            if isinstance(self.road_condition, RoadCondition)
            else RoadCondition(self.road_condition)
        )
        self.tire_type = (
            self.tire_type if isinstance(self.tire_type, TireType) else TireType(self.tire_type)
        )
        self.weather = self.weather if isinstance(self.weather, Weather) else Weather(self.weather)

        self.velocity = max(0.0, float(self.velocity))
        self.slope = max(-30.0, min(30.0, float(self.slope)))
        self.tire_wear = max(0.0, min(100.0, float(self.tire_wear)))
        self.reaction_time = max(0.05, float(self.reaction_time))
        self.mass = max(500.0, float(self.mass))
        self.load = max(0.0, float(self.load))
        self.temperature = float(self.temperature)
        self.visibility = max(1.0, float(self.visibility))
        self.obstacle_distance = max(0.0, float(self.obstacle_distance))
        self.safety_margin = max(0.0, float(self.safety_margin))
        self.has_abs = bool(self.has_abs)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "BrakingParams":
        return cls(**data)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["road_condition"] = self.road_condition.value
        data["tire_type"] = self.tire_type.value
        data["weather"] = self.weather.value
        return data

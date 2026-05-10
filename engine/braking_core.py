from __future__ import annotations

from engine.algorithms import (
    ClassicBrakingAlgorithm,
    SegmentedBrakingAlgorithm,
    WeightedBrakingAlgorithm,
)
from engine.algorithms.base import BrakingAlgorithm, BrakingResult
from engine.vehicle_params import BrakingParams


class BrakingEngine:
    def __init__(self) -> None:
        self._algorithms: dict[str, BrakingAlgorithm] = {}
        self.register(ClassicBrakingAlgorithm())
        self.register(WeightedBrakingAlgorithm())
        self.register(SegmentedBrakingAlgorithm())

    def register(self, algorithm: BrakingAlgorithm) -> None:
        self._algorithms[algorithm.name()] = algorithm

    def get_algorithm(self, name: str) -> BrakingAlgorithm:
        if name not in self._algorithms:
            raise KeyError(f"Unknown algorithm: {name}")
        return self._algorithms[name]

    def calculate(self, algo_name: str, params: BrakingParams) -> BrakingResult:
        return self.get_algorithm(algo_name).calculate(params)

    def compare(
        self,
        params: BrakingParams,
        algorithms: list[str] | None = None,
    ) -> dict[str, BrakingResult]:
        selected = algorithms or self.list_algorithms()
        return {name: self.calculate(name, params) for name in selected}

    def list_algorithms(self) -> list[str]:
        return list(self._algorithms.keys())

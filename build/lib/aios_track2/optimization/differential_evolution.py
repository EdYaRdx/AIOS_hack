from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Sequence

import numpy as np
from numpy.typing import NDArray


FloatArray = NDArray[np.float64]


@dataclass(frozen=True, slots=True)
class DifferentialEvolutionResult:
    vector: FloatArray
    objective: float
    evaluations: int


class DifferentialEvolution:
    def __init__(
        self,
        *,
        population_size: int = 20,
        generations: int = 50,
        mutation: float = 0.8,
        crossover: float = 0.7,
        seed: int = 42,
    ) -> None:
        if population_size < 4 or generations < 1:
            raise ValueError("population_size >= 4 and generations >= 1 are required")
        if not 0 < mutation <= 2 or not 0 <= crossover <= 1:
            raise ValueError("invalid mutation or crossover")
        self.population_size = population_size
        self.generations = generations
        self.mutation = mutation
        self.crossover = crossover
        self.seed = seed

    def minimize(
        self, objective: Callable[[FloatArray], float], bounds: Sequence[tuple[float, float]]
    ) -> DifferentialEvolutionResult:
        if not bounds or any(high <= low for low, high in bounds):
            raise ValueError("each bound must have high > low")
        rng = np.random.default_rng(self.seed)
        lower = np.asarray([item[0] for item in bounds], dtype=np.float64)
        upper = np.asarray([item[1] for item in bounds], dtype=np.float64)
        population = rng.uniform(lower, upper, size=(self.population_size, len(bounds)))
        scores = np.asarray([objective(vector) for vector in population], dtype=np.float64)
        evaluations = self.population_size
        for _ in range(self.generations):
            for index in range(self.population_size):
                pool = np.delete(np.arange(self.population_size), index)
                a, b, c = rng.choice(pool, size=3, replace=False)
                mutant = np.clip(population[a] + self.mutation * (population[b] - population[c]), lower, upper)
                mask = rng.random(len(bounds)) < self.crossover
                mask[rng.integers(0, len(bounds))] = True
                trial = np.where(mask, mutant, population[index])
                trial_score = float(objective(trial))
                evaluations += 1
                if trial_score <= scores[index]:
                    population[index] = trial
                    scores[index] = trial_score
        best = int(np.argmin(scores))
        return DifferentialEvolutionResult(population[best].copy(), float(scores[best]), evaluations)

from __future__ import annotations

from dataclasses import dataclass, replace
from itertools import count
from typing import Mapping

from aios_track2.domain import Candidate, ControlSchedule, FieldState, ScheduleStep, WellControl, WellMode

from .evaluator import CandidateEvaluator
from .models import CandidateEvaluation, EvaluationStatus


@dataclass(frozen=True, slots=True)
class BeamSearchConfig:
    beam_width: int = 4
    iterations: int = 3
    rate_step: float = 10.0
    regional_factors: tuple[float, ...] = (0.9, 1.1)
    allow_conversion: bool = False

    def __post_init__(self) -> None:
        if self.beam_width < 1 or self.iterations < 1 or self.rate_step <= 0:
            raise ValueError("beam_width, iterations, and rate_step must be positive")


class HierarchicalCandidateGenerator:
    """Upper discrete, regional target, then lower bounded-correction neighbors."""

    def __init__(
        self,
        config: BeamSearchConfig | None = None,
        *,
        regions: Mapping[str, str] | None = None,
    ) -> None:
        self.config = config or BeamSearchConfig()
        self.regions = dict(regions or {})
        self._ids = count(1)

    def neighbors(self, candidate: Candidate) -> tuple[Candidate, ...]:
        if not candidate.schedule.steps:
            return ()
        generated: list[ControlSchedule] = []

        # Upper level: sparse STOP and optional producer-to-injector conversion.
        last_index = len(candidate.schedule.steps) - 1
        for control in candidate.schedule.steps[last_index].controls:
            if control.mode is not WellMode.SHUT:
                generated.append(self._replace_control(candidate.schedule, last_index, replace(control, mode=WellMode.SHUT, target_rate=0)))
            if self.config.allow_conversion and control.mode is WellMode.PRODUCER:
                generated.append(self._replace_control(candidate.schedule, last_index, replace(control, mode=WellMode.INJECTOR)))

        # Regional level: scale controls sharing a region across the horizon.
        region_ids = sorted(set(self.regions.get(well_id, "field") for well_id in candidate.schedule.well_ids))
        for region_id in region_ids:
            for factor in self.config.regional_factors:
                generated.append(self._scale_region(candidate.schedule, region_id, factor))

        # Lower level: bounded per-well rate corrections on the latest step.
        for control in candidate.schedule.steps[last_index].controls:
            if control.mode is WellMode.SHUT:
                continue
            for delta in (-self.config.rate_step, self.config.rate_step):
                updated = replace(control, target_rate=max(0.0, control.target_rate + delta))
                generated.append(self._replace_control(candidate.schedule, last_index, updated))

        unique: dict[str, ControlSchedule] = {}
        for schedule in generated:
            key = repr(schedule.steps)
            unique[key] = schedule
        return tuple(
            Candidate(
                f"{candidate.candidate_id}-n{next(self._ids):04d}",
                schedule,
                parent_id=candidate.candidate_id,
                metadata={"generator": "hierarchical"},
            )
            for schedule in unique.values()
        )

    @staticmethod
    def _replace_control(schedule: ControlSchedule, step_index: int, updated: WellControl) -> ControlSchedule:
        steps = list(schedule.steps)
        controls = tuple(updated if item.well_id == updated.well_id else item for item in steps[step_index].controls)
        steps[step_index] = ScheduleStep(steps[step_index].date, controls)
        return ControlSchedule(tuple(steps), schedule.name, schedule.provenance)

    def _scale_region(self, schedule: ControlSchedule, region_id: str, factor: float) -> ControlSchedule:
        steps = tuple(
            ScheduleStep(
                step.date,
                tuple(
                    replace(control, target_rate=control.target_rate * factor)
                    if control.mode is not WellMode.SHUT and self.regions.get(control.well_id, "field") == region_id
                    else control
                    for control in step.controls
                ),
            )
            for step in schedule.steps
        )
        return ControlSchedule(steps, schedule.name, schedule.provenance)


class BeamSearchOptimizer:
    def __init__(self, generator: HierarchicalCandidateGenerator) -> None:
        self.generator = generator

    def optimize(
        self, initial: Candidate, state: FieldState, evaluator: CandidateEvaluator
    ) -> tuple[CandidateEvaluation, tuple[CandidateEvaluation, ...]]:
        first = evaluator.evaluate(initial, state)
        history: list[CandidateEvaluation] = [first]
        beam = [first]
        for _ in range(self.generator.config.iterations):
            candidates = [neighbor for item in beam for neighbor in self.generator.neighbors(item.candidate)]
            if not candidates:
                break
            evaluated = [evaluator.evaluate(candidate, state) for candidate in candidates]
            history.extend(evaluated)
            scored = [item for item in evaluated if item.status is EvaluationStatus.SCORED]
            if not scored:
                break
            beam = sorted(scored, key=lambda item: (-item.risk_adjusted_score, item.candidate.candidate_id))[
                : self.generator.config.beam_width
            ]
        viable = [item for item in history if item.status is EvaluationStatus.SCORED]
        if not viable:
            return first, tuple(history)
        best = sorted(viable, key=lambda item: (-item.risk_adjusted_score, item.candidate.candidate_id))[0]
        return best, tuple(history)

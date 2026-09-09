from __future__ import annotations

from pathlib import Path
import shutil
from typing import Any, Iterable

from aios_track2.constraints import ConstraintEngine
from aios_track2.data import ModelZScheduleWriter
from aios_track2.domain import Candidate
from aios_track2.economics import OfficialChddAdapter
from aios_track2.optimization import CandidateEvaluator
from aios_track2.runtime.regions import RegionMap, resolve_region_map
from aios_track2.runtime.scenario import OptimizationScenario
from aios_track2.simulator import TrajectoryProvider

from .analytics import (
    ConstraintSummary,
    FieldSummary,
    ProviderStatusSummary,
    RegionSummary,
    ScenarioAnalytics,
    ScenarioBrief,
    SearchPriorsSummary,
    WellSummary,
)
from .intents import ConstraintReview, InjectionSearchIntent, ProductionSearchIntent
from .schemas import CandidateSummary


class AiosAgentTools:
    """Transport-neutral tool facade for a future external agent harness.

    Every returned object is a project-owned typed value with ``to_dict``; no
    LLM, MCP, Node, or numerical-framework object crosses this boundary.
    """

    def __init__(
        self,
        scenario: OptimizationScenario,
        *,
        provider: TrajectoryProvider | None = None,
        evaluator: CandidateEvaluator | None = None,
        region_map: RegionMap | None = None,
    ) -> None:
        self.scenario = scenario
        self.region_map = region_map or resolve_region_map(scenario)
        if provider is None:
            from aios_track2.runtime.providers import build_trajectory_provider

            provider = build_trajectory_provider(scenario.provider)
        self.provider = provider
        self.status = provider.status()
        if evaluator is not None and evaluator.trajectory_provider is not provider:
            raise ValueError("injected provider and evaluator must use the same provider instance")
        if evaluator is not None:
            runtime_config = getattr(evaluator.chdd, "runtime_config", None)
            if runtime_config is None or runtime_config.to_dict() != scenario.economic.to_dict():
                raise ValueError("injected evaluator economic configuration does not match scenario")
        self.evaluator = evaluator or CandidateEvaluator(
            provider,
            ConstraintEngine(scenario.constraints),
            OfficialChddAdapter(runtime_config=scenario.economic),
            risk_config=scenario.risk,
            evaluation_start=scenario.evaluation_horizon.start,
            evaluation_end=scenario.evaluation_horizon.end,
        )
        if evaluator is not None:
            if evaluator.evaluation_start is None:
                evaluator.evaluation_start = scenario.evaluation_horizon.start
                evaluator.evaluation_end = scenario.evaluation_horizon.end
            elif (
                evaluator.evaluation_start != scenario.evaluation_horizon.start
                or evaluator.evaluation_end != scenario.evaluation_horizon.end
            ):
                raise ValueError("injected evaluator evaluation horizon does not match scenario")
        self._run_result: Any = None

    def get_scenario_brief(self) -> ScenarioBrief:
        return self._analytics().get_scenario_brief()

    def get_field_summary(self) -> FieldSummary:
        return self._analytics().get_field_summary()

    def get_region_summaries(self) -> tuple[RegionSummary, ...]:
        return self._analytics().get_region_summaries()

    def get_region_summary(self, region_id: str) -> RegionSummary:
        return self._analytics().get_region_summary(region_id)

    def get_well_summary(self, well_id: str) -> WellSummary:
        return self._analytics().get_well_summary(well_id)

    def get_search_priors(self) -> SearchPriorsSummary:
        return self._analytics().get_search_priors()

    def get_constraint_summary(self) -> ConstraintSummary:
        return self._analytics().get_constraint_summary()

    def get_provider_status(self) -> ProviderStatusSummary:
        return self._analytics().get_provider_status()

    def compile_search_plan(
        self,
        production_intent: ProductionSearchIntent | None = None,
        injection_intent: InjectionSearchIntent | None = None,
        additional_intents: tuple[ProductionSearchIntent | InjectionSearchIntent, ...] = (),
        constraint_review: ConstraintReview | None = None,
    ) -> Any:
        from aios_track2.runtime.search_plan import SearchPlanCompiler

        return SearchPlanCompiler().compile(
            self.scenario,
            production_intent=production_intent,
            injection_intent=injection_intent,
            additional_intents=additional_intents,
            constraint_review=constraint_review,
            region_map=self.region_map,
        )

    def evaluate_candidate(self, candidate: Candidate) -> CandidateSummary:
        return CandidateSummary.from_evaluation(self.evaluator.evaluate(candidate, self.scenario.initial_state))

    def run_optimization(
        self,
        production_intent: ProductionSearchIntent | None = None,
        injection_intent: InjectionSearchIntent | None = None,
        additional_intents: tuple[ProductionSearchIntent | InjectionSearchIntent, ...] = (),
        constraint_review: ConstraintReview | None = None,
    ) -> Any:
        from aios_track2.runtime.optimize import optimize_scenario

        self._run_result = optimize_scenario(
            self.scenario,
            production_intent=production_intent,
            injection_intent=injection_intent,
            additional_intents=additional_intents,
            constraint_review=constraint_review,
            provider=self.provider,
            evaluator=self.evaluator,
        )
        return self._run_result

    def compare_candidates(self, candidates: Iterable[Candidate]) -> tuple[Any, ...]:
        from aios_track2.runtime.report import RunCandidateSummary

        baseline = self.evaluator.evaluate(
            Candidate(f"{self.scenario.scenario_id}-baseline", self.scenario.baseline_schedule),
            self.scenario.initial_state,
        )
        evaluations = [self.evaluator.evaluate(candidate, self.scenario.initial_state) for candidate in candidates]
        return tuple(RunCandidateSummary.from_evaluation(item, baseline) for item in evaluations)

    def get_run_result(self) -> Any:
        return self._run_result

    def get_candidate_summary(self, candidate_id: str) -> dict[str, Any]:
        if self._run_result is None:
            return {"candidate_id": candidate_id, "status": "not_available"}
        for candidate in self._run_result.report.top_candidates:
            if candidate.candidate_id == candidate_id:
                return candidate.to_dict()
        return {"candidate_id": candidate_id, "status": "not_found"}

    def compare_candidate_ids(self, candidate_ids: Iterable[str]) -> tuple[dict[str, Any], ...]:
        return tuple(self.get_candidate_summary(candidate_id) for candidate_id in candidate_ids)

    def export_selected_schedule(self) -> dict[str, Any]:
        """Return a bounded artifact status; callers never provide a filesystem path."""
        if self._run_result is None:
            return {"available": False, "status": "run_not_completed"}
        return {
            "available": True,
            "status": "artifact_ready",
            "not_validation_ready": self._run_result.report.flags.get("not_validation_ready", True),
        }

    def export_schedule(self, candidate: Candidate | None = None, path: str | Path | None = None) -> Path:
        if path is None:
            raise ValueError("path is required for schedule export")
        target = Path(path)
        if candidate is not None:
            return ModelZScheduleWriter().write(candidate.schedule, target)
        if self._run_result is None:
            raise ValueError("run_optimization must run before exporting the selected schedule")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(self._run_result.schedule_path, target)
        return target

    def _analytics(self) -> ScenarioAnalytics:
        baseline = self._run_result.report.baseline if self._run_result is not None else None
        return ScenarioAnalytics(self.scenario, self.status, region_map=self.region_map, baseline_evaluation=baseline)

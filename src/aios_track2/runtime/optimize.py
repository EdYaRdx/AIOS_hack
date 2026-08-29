from __future__ import annotations

from dataclasses import asdict
import json
from pathlib import Path
from typing import Any

from aios_track2.constraints import ConstraintEngine
from aios_track2.data import ModelZScheduleParser, ModelZScheduleWriter
from aios_track2.domain import Candidate, ControlSchedule
from aios_track2.economics import OfficialChddAdapter
from aios_track2.mas import CoordinationRequest, NumericalPlanningTools, OfflineFieldCoordinator
from aios_track2.mas.intents import ConstraintReview, InjectionSearchIntent, ProductionSearchIntent, to_jsonable
from aios_track2.mas.schemas import CandidateSummary
from aios_track2.optimization import BeamSearchOptimizer, CandidateEvaluator, HierarchicalCandidateGenerator
from aios_track2.simulator import ProviderUnavailableError

from .providers import build_trajectory_provider
from .regions import resolve_region_map
from .report import OptimizationRunReport, OptimizationRunResult, RunCandidateSummary, RunResult
from .scenario import OptimizationScenario
from .search_plan import SearchPlanCompiler


def optimize_scenario(
    scenario: OptimizationScenario,
    *,
    production_intent: ProductionSearchIntent | None = None,
    injection_intent: InjectionSearchIntent | None = None,
    constraint_review: ConstraintReview | None = None,
) -> RunResult:
    provider = build_trajectory_provider(scenario.provider)
    status = provider.status()
    if not status.available:
        raise ProviderUnavailableError(status.detail)

    region_map = resolve_region_map(scenario)
    search_plan = SearchPlanCompiler().compile(
        scenario,
        production_intent=production_intent,
        injection_intent=injection_intent,
        constraint_review=constraint_review,
        region_map=region_map,
    )

    evaluator = CandidateEvaluator(
        provider,
        ConstraintEngine(scenario.constraints),
        OfficialChddAdapter(),
        risk_config=scenario.risk,
    )
    tools = NumericalPlanningTools(
        BeamSearchOptimizer(
            HierarchicalCandidateGenerator(
                scenario.optimizer,
                regions=region_map.mapping,
                search_plan=search_plan,
            )
        ),
        evaluator,
    )
    decision = OfflineFieldCoordinator(tools).coordinate(
        CoordinationRequest(
            scenario.effective_run_id,
            Candidate(f"{scenario.scenario_id}-seed", scenario.baseline_schedule),
            scenario.initial_state,
            objective=scenario.objective,
        )
    )
    optimizer_diagnostics = asdict(tools.optimizer.last_diagnostics)
    baseline_evaluation = decision.baseline_evaluation or decision.history[0]
    ranked_evaluations = sorted(
        decision.history,
        key=lambda item: (
            0 if item.status.value == "scored" else 1,
            -(item.risk_adjusted_score if item.status.value == "scored" else float("-inf")),
            item.candidate.candidate_id,
        ),
    )
    top_evaluations = []
    seen_candidate_ids: set[str] = set()
    for evaluation in ranked_evaluations:
        if evaluation.candidate.candidate_id in seen_candidate_ids:
            continue
        seen_candidate_ids.add(evaluation.candidate.candidate_id)
        top_evaluations.append(evaluation)
        if len(top_evaluations) >= scenario.artifacts.top_k:
            break

    run_dir = scenario.artifacts.output_root / scenario.effective_run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    schedule_path = run_dir / scenario.artifacts.schedule_filename
    report_path = run_dir / scenario.artifacts.report_filename
    manifest_path = run_dir / scenario.artifacts.manifest_filename

    ModelZScheduleWriter().write(decision.selected_candidate.schedule, schedule_path)
    parseback = validate_supported_schedule_parseback(decision.selected_candidate.schedule, schedule_path)
    high_fidelity_verified = decision.selected.economic_value_status == "high_fidelity_verified"
    provider_status = {
        "name": provider.name,
        "available": status.available,
        "authoritative": status.authoritative,
        "provenance": status.provenance.value,
        "detail": status.detail,
        "blocker_id": status.blocker_id,
    }
    from aios_track2.mas.analytics import ScenarioAnalytics

    analytics = ScenarioAnalytics(
        scenario,
        status,
        region_map=region_map,
        baseline_evaluation=baseline_evaluation,
    )
    optimized_summary = RunCandidateSummary.from_evaluation(
        next(
            item for item in decision.history
            if item.candidate.candidate_id == decision.selected_candidate.candidate_id
        ),
        baseline_evaluation,
    )
    baseline_chdd = baseline_evaluation.predicted_chdd_m
    optimized_chdd = optimized_summary.predicted_chdd_m
    delta_chdd = optimized_chdd - baseline_chdd if optimized_chdd is not None and baseline_chdd is not None else None
    delta_percent = (delta_chdd / baseline_chdd * 100.0) if delta_chdd is not None and baseline_chdd else None
    report = OptimizationRunReport(
        schema_version="aios.track2.run-report.v1",
        run_id=scenario.effective_run_id,
        scenario_id=scenario.scenario_id,
        objective=scenario.objective,
        mode=decision.mode,
        accepted_by_pipeline=decision.accepted,
        selected=CandidateSummary.from_evaluation(
            next(item for item in decision.history if item.candidate.candidate_id == decision.selected_candidate.candidate_id)
        ).to_dict(),
        baseline=CandidateSummary.from_evaluation(baseline_evaluation).to_dict(),
        optimized=optimized_summary,
        baseline_chdd_m=baseline_chdd,
        optimized_chdd_m=optimized_chdd,
        delta_chdd_m=delta_chdd,
        delta_chdd_percent=delta_percent,
        baseline_economic_value_status=baseline_evaluation.economic_value_status,
        optimized_economic_value_status=decision.selected.economic_value_status,
        economic_authority="official-organizer-python",
        top_candidates=tuple(RunCandidateSummary.from_evaluation(item, baseline_evaluation) for item in top_evaluations),
        diagnostics=optimizer_diagnostics,
        constraint_summary=analytics.get_constraint_summary().to_dict(),
        provider_status=provider_status,
        provider_invocation_count=getattr(provider, "invocation_count", None),
        search_plan=search_plan.to_dict(),
        region_map=region_map.to_dict(),
        traces=tuple(trace.to_dict() for trace in decision.traces),
        artifact={"schedule": str(schedule_path), "report": str(report_path), "manifest": str(manifest_path)},
        schedule_parseback=parseback,
        flags={
            "high_fidelity_verified": high_fidelity_verified,
            "organizer_validation_ready": high_fidelity_verified and decision.selected.validation_ready,
            "core_integration_ready": True,
            "sparse_hierarchical_optimizer_ready": True,
            "harness_domain_boundary_ready": True,
        },
        limitations=(
            "Run is not high-fidelity verified unless high_fidelity_verified is true.",
            "Research observations are future optimizer priors, not hard constraints.",
            "Spatial regions are search groupings, not hydrodynamic connectivity claims.",
        ),
        alternatives_considered=decision.alternatives_considered,
        explanation=decision.explanation,
        warnings=(
            "Run is not high-fidelity verified unless high_fidelity_verified is true.",
            "Historical Model Z control statistics are future optimizer priors, not hard constraints.",
        ),
    )
    _write_json(report_path, report.to_dict())
    _write_json(
        manifest_path,
        {
            "run_id": scenario.effective_run_id,
            "scenario_id": scenario.scenario_id,
            "artifacts": {
                "schedule": str(schedule_path),
                "report": str(report_path),
                "manifest": str(manifest_path),
            },
            "report_schema_version": report.schema_version,
            "source_tree": "src/aios_track2",
            "organizer_originals_modified": False,
            "official_chdd_modified": False,
        },
    )
    return RunResult(
        scenario.effective_run_id,
        run_dir,
        report_path,
        schedule_path,
        manifest_path,
        report,
    )


def validate_supported_schedule_parseback(schedule: ControlSchedule, path: str | Path) -> dict[str, Any]:
    parsed = ModelZScheduleParser().parse(path)
    expected = _schedule_signature(schedule)
    actual = _schedule_signature(parsed.schedule)
    overwritten = [
        {
            "date": event.date.isoformat(),
            "well_id": event.control.well_id,
            "keyword": event.keyword,
        }
        for event in parsed.command_events
        if event.overwritten_by_later_same_date_command
    ]
    return {
        "readable": True,
        "supported_subset_match": actual == expected,
        "expected_controls": len(expected),
        "actual_controls": len(actual),
        "overwritten_same_date_commands": overwritten,
    }


def _schedule_signature(schedule: ControlSchedule) -> tuple[tuple[str, str, str, float], ...]:
    return tuple(
        sorted(
            (
                step.date.isoformat(),
                control.well_id,
                control.mode.value,
                round(float(control.target_rate), 10),
            )
            for step in schedule.steps
            for control in step.controls
        )
    )


def _write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(to_jsonable(payload), ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

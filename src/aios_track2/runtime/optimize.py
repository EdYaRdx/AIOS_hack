from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Any

from aios_track2.constraints import ConstraintEngine
from aios_track2.data import ModelZScheduleParser, ModelZScheduleWriter
from aios_track2.domain import Candidate, ControlSchedule
from aios_track2.economics import OfficialChddAdapter
from aios_track2.mas import CoordinationRequest, NumericalPlanningTools, OfflineFieldCoordinator
from aios_track2.optimization import BeamSearchOptimizer, CandidateEvaluator, HierarchicalCandidateGenerator
from aios_track2.simulator import ProviderUnavailableError, TrajectoryProvider

from .providers import build_trajectory_provider
from .scenario import OptimizationScenario


@dataclass(frozen=True, slots=True)
class OptimizationRunResult:
    run_id: str
    run_dir: Path
    report_path: Path
    schedule_path: Path
    manifest_path: Path
    payload: dict[str, Any]


def optimize_scenario(scenario: OptimizationScenario) -> OptimizationRunResult:
    provider = build_trajectory_provider(scenario.provider)
    status = provider.status()
    if not status.available:
        raise ProviderUnavailableError(status.detail)

    evaluator = CandidateEvaluator(
        provider,
        ConstraintEngine(scenario.constraints),
        OfficialChddAdapter(),
        risk_config=scenario.risk,
    )
    tools = NumericalPlanningTools(
        BeamSearchOptimizer(HierarchicalCandidateGenerator(scenario.optimizer)),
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

    run_dir = scenario.artifacts.output_root / scenario.effective_run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    schedule_path = run_dir / scenario.artifacts.schedule_filename
    report_path = run_dir / scenario.artifacts.report_filename
    manifest_path = run_dir / scenario.artifacts.manifest_filename

    ModelZScheduleWriter().write(decision.selected_candidate.schedule, schedule_path)
    parseback = validate_supported_schedule_parseback(decision.selected_candidate.schedule, schedule_path)
    high_fidelity_verified = decision.selected.economic_value_status == "high_fidelity_verified"
    payload = {
        "run_id": scenario.effective_run_id,
        "scenario_id": scenario.scenario_id,
        "objective": scenario.objective,
        "mode": decision.mode,
        "accepted_by_pipeline": decision.accepted,
        "selected": asdict(decision.selected),
        "alternatives_considered": decision.alternatives_considered,
        "explanation": decision.explanation,
        "official_chdd_authority": "official-organizer-python",
        "trajectory_provider": provider.name,
        "provider_status": asdict(status),
        "provider_invocation_count": getattr(provider, "invocation_count", None),
        "optimizer_diagnostics": optimizer_diagnostics,
        "high_fidelity_verified": high_fidelity_verified,
        "organizer_validation_ready": high_fidelity_verified and decision.selected.validation_ready,
        "schedule_path": str(schedule_path),
        "report_path": str(report_path),
        "manifest_path": str(manifest_path),
        "schedule_parseback": parseback,
        "traces": [asdict(trace) for trace in decision.traces],
        "phase": "EVIDENCE_BASED_SPARSE_HIERARCHICAL_OPTIMIZER_PHASE_2",
        "core_integration_ready": True,
        "sparse_hierarchical_optimizer_ready": True,
        "warnings": [
            "Run is not high-fidelity verified unless high_fidelity_verified is true.",
            "Historical Model Z control statistics are future optimizer priors, not hard constraints.",
        ],
    }
    _write_json(report_path, payload)
    _write_json(
        manifest_path,
        {
            "run_id": scenario.effective_run_id,
            "scenario_id": scenario.scenario_id,
            "artifacts": {
                "schedule": str(schedule_path),
                "report": str(report_path),
            },
            "source_tree": "src/aios_track2",
            "organizer_originals_modified": False,
            "official_chdd_modified": False,
        },
    )
    return OptimizationRunResult(
        scenario.effective_run_id,
        run_dir,
        report_path,
        schedule_path,
        manifest_path,
        payload,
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


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")

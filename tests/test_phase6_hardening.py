from __future__ import annotations

from dataclasses import replace
from datetime import date
import json
from pathlib import Path
import re
import zipfile

from fastapi.testclient import TestClient

from aios_track2.api import create_app
from aios_track2.constraints import ConstraintConfig, ConstraintEngine, TrajectoryConstraintEngine
from aios_track2.domain import (
    Candidate,
    ControlSchedule,
    FieldState,
    Provenance,
    ScheduleStep,
    Trajectory,
    TrajectoryPoint,
    WellControl,
    WellMode,
)
from aios_track2.economics import OfficialChddAdapter
from aios_track2.mas import LlmResponse
from aios_track2.optimization import (
    BeamSearchConfig,
    CandidateEvaluator,
    EvaluationStatus,
    SearchBudget,
    SearchEventType,
    SearchPlan,
)
from aios_track2.optimization.hierarchical import HierarchicalCandidateGenerator
from aios_track2.runtime import (
    ArtifactConfig,
    HorizonConfig,
    MasConfig,
    OptimizationScenario,
    ProviderConfig,
    build_readiness_snapshot,
    build_submission,
    export_experiment_csv,
    optimize_scenario,
    run_experiment,
)
from aios_track2.runtime.acceptance import build_full_horizon_scenario
from aios_track2.runtime.explanation import build_scenario_inspector
from aios_track2.runtime.experiments import ExperimentSpec
from aios_track2.simulator import SyntheticDeclineProvider
from aios_track2.optimization import RiskConfig


def _schedule(*controls: WellControl, steps: int = 1) -> ControlSchedule:
    return ControlSchedule(
        tuple(
            ScheduleStep(
                date(2025, month, 1),
                controls,
            )
            for month in range(1, steps + 1)
        ),
        provenance=Provenance.SYNTHETIC_MOCK,
    )


def _scenario(tmp_path: Path, *, schedule: ControlSchedule | None = None) -> OptimizationScenario:
    schedule = schedule or _schedule(WellControl("P1", WellMode.PRODUCER, 50.0))
    return OptimizationScenario(
        scenario_id="phase6-test",
        baseline_schedule=schedule,
        initial_state=FieldState(schedule.steps[0].date, ()),
        horizon=HorizonConfig(schedule.steps[0].date, len(schedule.steps)),
        constraints=ConstraintConfig(max_producer_liquid_rate=500.0, max_injection_rate=500.0),
        provider=ProviderConfig("synthetic_mock"),
        optimizer=BeamSearchConfig(iterations=1, regional_factors=(), total_evaluation_budget=4, seed=42),
        risk=RiskConfig(),
        mas=MasConfig(mode="offline_deterministic"),
        artifacts=ArtifactConfig(output_root=tmp_path / "runs"),
    )


class OverLimitProvider(SyntheticDeclineProvider):
    def predict(self, state: FieldState, schedule: ControlSchedule) -> Trajectory:
        trajectory = super().predict(state, schedule)
        return replace(
            trajectory,
            points=tuple(
                replace(point, wlpr=100.0, monthly_liquid=100.0 * 31.0)
                if point.mode is WellMode.PRODUCER
                else point
                for point in trajectory.points
            ),
        )


class CountingChdd(OfficialChddAdapter):
    def __init__(self) -> None:
        super().__init__()
        self.calls = 0

    def evaluate(self, *args, **kwargs):
        self.calls += 1
        return super().evaluate(*args, **kwargs)


class RefiningLlmProvider:
    name = "phase6-refining-fake"

    def __init__(self) -> None:
        self.calls = 0

    def complete(self, request):
        self.calls += 1
        title = str((request.response_schema or {}).get("title", ""))
        if title == "CoordinatorPayload":
            is_review = any("coordinator_review" in str(message.get("content", "")) for message in request.messages)
            payload = {
                "accepted": True,
                "needs_optimization": True,
                "continue_planning": True,
                "selected_regions": [],
                "selected_wells": ["P1"],
                "accept_stop": "accept",
                "reason_codes": ["bounded_review"],
                "rationale": "refine once" if not is_review else "refine once more is forbidden",
                "confidence": 0.9,
            }
        elif request.agent_name == "injection_planner":
            payload = {
                "candidate_wells": [],
                "target_regions": [],
                "reason_codes": ["no_injection_scope"],
                "confidence": 0.8,
            }
        else:
            payload = {
                "candidate_wells": ["P1"],
                "target_regions": [],
                "reason_codes": ["bounded_scope"],
                "confidence": 0.8,
            }
        return LlmResponse(
            content=json.dumps(payload),
            model=request.model,
            provider_route=request.provider_route,
        )


def test_unknown_constraints_are_explicit_and_not_submission_feasible() -> None:
    schedule = _schedule(
        WellControl("P1", WellMode.PRODUCER, 50.0),
        WellControl("I1", WellMode.INJECTOR, 20.0),
    )
    report = ConstraintEngine(
        ConstraintConfig(max_producer_liquid_rate=None, max_injection_rate=None)
    ).evaluate_and_repair(schedule)

    assert report.feasible is True
    assert report.validation_ready is False
    assert report.submission_feasible is False
    assert report.unknown_constraints == ("max_producer_liquid_rate", "max_injection_rate")
    assert report.constraint_status["max_producer_liquid_rate"].value == "unknown"


def test_post_trajectory_gate_rejects_before_chdd() -> None:
    provider = OverLimitProvider()
    chdd = CountingChdd()
    candidate = Candidate("over-limit", _schedule(WellControl("P1", WellMode.PRODUCER, 50.0)))
    evaluation = CandidateEvaluator(
        provider,
        ConstraintEngine(ConstraintConfig(max_producer_liquid_rate=500.0, max_injection_rate=500.0)),
        chdd,
        trajectory_constraint_engine=TrajectoryConstraintEngine(
            ConstraintConfig(max_producer_liquid_rate=50.0, max_injection_rate=500.0)
        ),
    ).evaluate(candidate, FieldState(date(2025, 1, 1), ()))

    assert evaluation.status is EvaluationStatus.REJECTED
    assert evaluation.failure_type == "TRAJECTORY_CONSTRAINT_FAILED"
    assert evaluation.trajectory_validated is True
    assert evaluation.constraint_report.trajectory_checked is True
    assert provider.status().available
    assert provider is not None
    assert chdd.calls == 0


def test_start_event_requires_prior_active_control_and_restores_it() -> None:
    schedule = ControlSchedule(
        (
            ScheduleStep(date(2025, 1, 1), (WellControl("P1", WellMode.PRODUCER, 40.0),)),
            ScheduleStep(date(2025, 2, 1), (WellControl("P1", WellMode.SHUT),)),
        ),
        provenance=Provenance.SYNTHETIC_MOCK,
    )
    plan = SearchPlan(
        candidate_wells=("P1",),
        start_date=date(2025, 2, 1),
        window_months=1,
        allowed_events=(SearchEventType.START,),
        producer_allowed_events=(SearchEventType.START,),
        injector_allowed_events=(),
        budget=SearchBudget(max_discrete_candidates=4, max_regions=1, max_selected_wells=1, total_evaluation_budget=4),
    )
    candidates = HierarchicalCandidateGenerator(
        BeamSearchConfig(iterations=1, regional_factors=(), total_evaluation_budget=4),
        search_plan=plan,
    ).neighbors(Candidate("seed", schedule))

    assert len(candidates) == 1
    assert candidates[0].schedule.steps[1].controls[0].mode is WellMode.PRODUCER
    assert candidates[0].schedule.steps[1].controls[0].target_rate == 40.0
    assert candidates[0].metadata["events"][0]["event_type"] == "start"


def test_mas_refine_runs_at_most_one_second_iteration(tmp_path: Path) -> None:
    reasoner = RefiningLlmProvider()
    scenario = _scenario(tmp_path)
    scenario = replace(scenario, mas=replace(scenario.mas, mode="live", max_llm_calls=8))
    result = optimize_scenario(
        scenario,
        llm_provider=reasoner,
    )

    assert result.report.diagnostics["mas_iterations"] == 2
    assert result.report.diagnostics["mas_review"]["continue_planning"] is True
    assert reasoner.calls == 4
    assert sorted(trace["details"]["iteration"] for trace in result.report.agent_trace if "iteration" in trace["details"]) == [1, 1, 1, 2]


def test_full_horizon_acceptance_builder_is_model_z_scale() -> None:
    scenario = build_full_horizon_scenario(output_root="outputs/phase6-test-shape")

    assert len(scenario.baseline_schedule.well_ids) == 103
    assert len(scenario.baseline_schedule.steps) == 224
    assert scenario.horizon.start == date(2007, 1, 1)
    assert scenario.initial_state.metadata["fidelity"] == "demo_default"
    assert scenario.initial_state.metadata["dynamic_values_available"] is False


def test_readiness_and_scenario_inspector_are_stable_and_secret_free(tmp_path: Path) -> None:
    scenario = _scenario(tmp_path)
    readiness = build_readiness_snapshot(Path.cwd()).to_dict()
    inspector = build_scenario_inspector(scenario, provider_status={"name": "synthetic"})
    serialized = json.dumps({"readiness": readiness, "inspector": inspector}, sort_keys=True)

    assert readiness["schema_version"] == "aios.track2.readiness.v1"
    assert readiness["flags"]["experiment_api_ready"] is True
    assert inspector["constraints"]["known"]["max_producer_liquid_rate"] == 500.0
    assert "POLZA_API_KEY" not in serialized
    assert "Bearer " not in serialized

    client = TestClient(create_app(repo_root=Path.cwd(), output_root=tmp_path / "api"))
    response = client.get("/api/scenarios/phase1-known-stub")
    assert response.status_code == 200
    assert response.json()["schema_version"] == "aios.track2.scenario-inspector.v1"


def test_submission_package_is_allowlisted_clean_and_deterministic(tmp_path: Path) -> None:
    first = build_submission(output=tmp_path / "first.zip")
    second = build_submission(output=tmp_path / "second.zip")

    assert first.manifest["artifact_included"] is False
    assert first.manifest["package_version"] == "0.1.0"
    assert first.manifest["official_chdd_version"] == "7.0.2-negative-row-filter"
    assert first.manifest["baseline_schedule_sha256"]
    assert "configs/phase1.known_stub.json" in first.manifest["config_hashes"]
    assert "phase1-known-stub" in first.manifest["scenario_ids"]
    assert "known_stub" in first.manifest["provider_types"]
    assert first.package_sha256 == second.package_sha256
    with zipfile.ZipFile(first.output) as archive:
        names = archive.namelist()
        assert archive.testzip() is None
        assert "package_manifest.json" in names
        assert "checksums.sha256" in names
        assert not any(
            name == ".env"
            or name.startswith(".git/")
            or name.startswith(".venv/")
            for name in names
        )
        assert not any("egg-info" in name or name.endswith(".pt") for name in names)
        payload = b"\n".join(archive.read(name) for name in names if name != ".env.example")
        assert b"POLZA_API_KEY=" not in payload
        assert re.search(rb"Bearer[ \t]+[A-Za-z0-9._~+/=-]{12,}", payload) is None
        assert archive.read(".env.example").count(b"POLZA_API_KEY=") == 1


def test_experiment_record_and_csv_export_are_machine_readable(tmp_path: Path) -> None:
    record = run_experiment(
        ExperimentSpec(
            "phase6-record",
            "configs/phase1.known_stub.json",
            provider="known_stub",
            seed=42,
            budget=4,
            output_root=tmp_path,
        )
    )
    record_path = tmp_path / "phase6-record" / "record.json"
    csv_path = tmp_path / "phase6-record" / "records.csv"
    assert record_path.is_file() and csv_path.is_file()
    assert json.loads(record_path.read_text(encoding="utf-8"))["schema_version"] == "aios.track2.experiment-record.v1"
    assert record["scenario_config_hash"]
    assert record["provider"] == "known-stub-trajectory-provider"
    assert "POLZA_API_KEY" not in record_path.read_text(encoding="utf-8")
    assert export_experiment_csv((record,), tmp_path / "copy.csv").is_file()

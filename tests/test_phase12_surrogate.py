from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from aios_track2.domain import Candidate, ControlSchedule, ScheduleStep, WellControl, WellMode
from aios_track2.runtime import CandidateSet, load_optimization_scenario
from aios_track2.optimization import HierarchicalCandidateGenerator
from aios_track2.runtime.regions import resolve_region_map
from aios_track2.runtime.search_plan import SearchPlanCompiler
from aios_track2.runtime.search_presets import resolve_search_preset
from aios_track2.runtime.providers import build_trajectory_provider, trajectory_provider_catalog
from aios_track2.runtime.scenario import ProviderConfig
from aios_track2.simulator import ProviderUnsupportedHorizonError, TrajectoryValidator


REPO_ROOT = Path(__file__).resolve().parents[1]
CHALLENGER = REPO_ROOT / "artifacts" / "team_surrogate" / "wellst-v1-6d2320a08a0a"
ENSEMBLE_ROOT = REPO_ROOT / "artifacts" / "team_surrogate" / "aggressive_vnext_ensemble_20260905"
CANONICAL = REPO_ROOT / "experiments" / "campaign" / "configs" / "baseline_real_initial_state_v1.json"


def _canonical():
    return load_optimization_scenario(CANONICAL)


def _validate(trajectory, provider, scenario, schedule=None) -> None:
    expected_schedule = schedule or scenario.baseline_schedule
    report = TrajectoryValidator().validate(
        trajectory,
        expected_well_ids=expected_schedule.well_ids,
        expected_dates=tuple(step.date for step in expected_schedule.steps),
        expected_provider=provider.name,
        expected_provenance=provider.provenance,
        expected_units=provider.trajectory_units,
    )
    assert report.valid


@pytest.mark.skipif(not CHALLENGER.is_dir(), reason="attached Phase 12 challenger is local and ignored")
def test_baseline_response_challenger_accepts_canonical_103x224_contract() -> None:
    scenario = _canonical()
    provider = build_trajectory_provider(
        ProviderConfig("team_surrogate_challenger", {"artifact_path": str(CHALLENGER), "device": "cpu"})
    )

    trajectory = provider.predict(scenario.initial_state, scenario.baseline_schedule)

    _validate(trajectory, provider, scenario)
    assert len(trajectory.points) == 103 * 224
    assert trajectory.metadata["prediction_mode"] == "baseline_response"
    assert trajectory.metadata["artifact_id"] == "wellst-v1-6d2320a08a0a"
    assert trajectory.metadata["checkpoint_sha256"] == (
        "6d2320a08a0aac46bd08913a772b35e97317fd3d202e4ff261ee93c3c5d85789"
    )
    assert trajectory.metadata["baseline_reference_available"] is True


@pytest.mark.skipif(not CHALLENGER.is_dir(), reason="attached Phase 12 challenger is local and ignored")
def test_baseline_response_challenger_is_sensitive_to_a_control_intervention() -> None:
    scenario = _canonical()
    provider = build_trajectory_provider(
        ProviderConfig("team_surrogate_challenger", {"artifact_path": str(CHALLENGER), "device": "cpu"})
    )
    baseline = provider.predict(scenario.initial_state, scenario.baseline_schedule)
    changed_steps: list[ScheduleStep] = []
    for index, step in enumerate(scenario.baseline_schedule.steps):
        controls = tuple(
            WellControl(control.well_id, WellMode.SHUT)
            if index == 0 and control.well_id == "6"
            else control
            for control in step.controls
        )
        changed_steps.append(replace(step, controls=controls))
    changed_schedule = ControlSchedule(tuple(changed_steps), name="phase12-stop-well-6")

    changed = provider.predict(scenario.initial_state, changed_schedule)

    assert any(
        left.monthly_oil != pytest.approx(right.monthly_oil)
        or left.monthly_liquid != pytest.approx(right.monthly_liquid)
        for left, right in zip(baseline.points, changed.points, strict=True)
    )


@pytest.mark.skipif(
    not all((ENSEMBLE_ROOT / member).is_dir() for member in ("seed07", "seed17", "seed42")),
    reason="attached Phase 12 ensemble is local and ignored",
)
def test_aggressive_ensemble_returns_valid_mean_and_disagreement_metadata() -> None:
    scenario = _canonical()
    short_schedule = ControlSchedule(tuple(scenario.baseline_schedule.steps[:4]), name="phase12-ensemble-smoke")
    provider = build_trajectory_provider(
        ProviderConfig(
            "team_surrogate_ensemble",
            {
                "artifact_paths": [str(ENSEMBLE_ROOT / member) for member in ("seed07", "seed17", "seed42")],
                "device": "cpu",
            },
        )
    )

    trajectory = provider.predict(scenario.initial_state, short_schedule)

    _validate(trajectory, provider, scenario, short_schedule)
    metadata = trajectory.metadata
    assert metadata["ensemble_members"] == 3
    assert metadata["uncertainty_calibrated"] is False
    assert len(metadata["member_artifacts"]) == 3
    assert provider.invocation_count == 1


def test_phase12_surrogate_catalog_exposes_challenger_and_ensemble() -> None:
    catalog = {item["type"]: item for item in trajectory_provider_catalog(REPO_ROOT)}
    assert "team_surrogate_challenger" in catalog
    assert "team_surrogate_ensemble" in catalog
    if CHALLENGER.is_dir():
        assert catalog["team_surrogate_challenger"]["available"] is True
    if ENSEMBLE_ROOT.is_dir():
        assert catalog["team_surrogate_ensemble"]["available"] is True


def test_candidate_set_round_trip_preserves_frozen_schedule(tmp_path: Path) -> None:
    scenario = _canonical()
    candidate = Candidate(
        "phase12-candidate",
        ControlSchedule(tuple(scenario.baseline_schedule.steps[:1]), name="frozen"),
    )
    candidate_set = CandidateSet.from_candidates(
        scenario_id=scenario.scenario_id,
        scenario_identity={"initial_state_date": "2007-01-01", "well_count": 103},
        search_preset="recommended_wide_16",
        seed=42,
        generator_config={"max_discrete_candidates": 16},
        candidates=(candidate,),
        baseline_schedule=scenario.baseline_schedule,
    )
    path = candidate_set.save(tmp_path / "candidate_set.json")

    restored = CandidateSet.load(path)

    assert restored.candidate_set_id == candidate_set.candidate_set_id
    assert restored.to_dict() == candidate_set.to_dict()
    assert restored.replay()[0].schedule.steps == candidate.schedule.steps
    assert restored.baseline_schedule_hash
    assert restored.candidate_records[0]["logical_schedule_sha256"]
    assert restored.candidate_records[0]["schedule_bytes_sha256"]


def test_candidate_set_can_freeze_generator_output_once() -> None:
    scenario = _canonical()
    preset = resolve_search_preset("recommended_wide_16")
    scenario = replace(scenario, optimizer=preset.apply(scenario.optimizer))
    region_map = resolve_region_map(scenario)
    plan = SearchPlanCompiler().compile(scenario, region_map=region_map)
    generator = HierarchicalCandidateGenerator(
        scenario.optimizer,
        regions=region_map.mapping,
        search_plan=plan,
    )
    generated = generator.neighbors(Candidate("phase12-freeze", scenario.baseline_schedule))

    candidate_set = CandidateSet.from_candidates(
        scenario_id=scenario.scenario_id,
        scenario_identity={"well_count": 103, "horizon_months": 224},
        search_preset="recommended_wide_16",
        seed=42,
        generator_config={"max_discrete_candidates": 16, "raw_unique_candidates": generator.last_unique_count},
        candidates=generated,
        baseline_schedule=scenario.baseline_schedule,
    )

    assert generator.last_generated_count == generator.last_unique_count
    assert len(candidate_set.replay()) == 16
    assert len(candidate_set.candidate_records) == 16
    assert all(record["changed_wells"] for record in candidate_set.candidate_records)


@pytest.mark.skipif(not CHALLENGER.is_dir(), reason="attached Phase 12 challenger is local and ignored")
def test_baseline_response_rejects_dates_outside_artifact_context() -> None:
    scenario = _canonical()
    provider = build_trajectory_provider(
        ProviderConfig("team_surrogate_challenger", {"artifact_path": str(CHALLENGER), "device": "cpu"})
    )
    outside = replace(
        scenario.baseline_schedule.steps[0],
        date=scenario.baseline_schedule.steps[0].date.replace(year=2006, month=12),
    )
    schedule = ControlSchedule((outside,), name="phase12-outside-context")

    with pytest.raises(ProviderUnsupportedHorizonError):
        provider.predict(scenario.initial_state, schedule)


@pytest.mark.skipif(
    not all((ENSEMBLE_ROOT / member).is_dir() for member in ("seed07", "seed17", "seed42")),
    reason="attached Phase 12 ensemble is local and ignored",
)
def test_aggressive_ensemble_retains_member_trajectories_for_diagnostics() -> None:
    scenario = _canonical()
    short_schedule = ControlSchedule(tuple(scenario.baseline_schedule.steps[:1]), name="phase12-members")
    provider = build_trajectory_provider(
        ProviderConfig(
            "team_surrogate_ensemble",
            {"artifact_paths": [str(ENSEMBLE_ROOT / member) for member in ("seed07", "seed17", "seed42")]},
        )
    )

    provider.predict(scenario.initial_state, short_schedule)

    assert len(provider.last_member_trajectories) == 3
    assert {trajectory.metadata["artifact_id"] for trajectory in provider.last_member_trajectories} == {
        "wellst-v1-0a199fcd385f",
        "wellst-v1-38b3252496f2",
        "wellst-v1-25fe46193114",
    }

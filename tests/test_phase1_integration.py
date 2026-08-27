from __future__ import annotations

from datetime import date
import json
from pathlib import Path

from aios_track2.constraints import ConstraintConfig, ConstraintEngine
from aios_track2.cli import main
from aios_track2.data import ModelZScheduleParser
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
from aios_track2.optimization import CandidateEvaluator, EvaluationStatus
from aios_track2.runtime import load_optimization_scenario, optimize_scenario
from aios_track2.simulator import KnownStubTrajectoryProvider, KnownTrajectoryCase


def _point(rate: float, oil: float) -> dict[str, object]:
    return {
        "date": "2025-01-01",
        "well_id": "P1",
        "mode": "producer" if rate > 0 else "shut",
        "wlpr": rate,
        "womr": oil / 31.0 if rate > 0 else 0.0,
        "monthly_liquid": rate * 31.0,
        "monthly_oil": oil,
        "bhp": 120.0,
        "thp": 30.0,
        "weff": 1.0 if rate > 0 else 0.0,
    }


def _scenario_payload(output_root: Path) -> dict[str, object]:
    return {
        "scenario_id": "phase1-known-stub",
        "run_id": "phase1-known-stub-run",
        "objective": "maximize_official_chdd_subject_to_constraints",
        "horizon": {"start": "2025-01-01", "months": 1},
        "baseline_schedule": {
            "name": "phase1-baseline",
            "provenance": "synthetic_mock",
            "steps": [
                {
                    "date": "2025-01-01",
                    "controls": [
                        {"well_id": "P1", "mode": "producer", "target_rate": 50.0},
                    ],
                }
            ],
        },
        "initial_state": {"date": "2025-01-01", "wells": []},
        "constraints": {
            "max_producer_liquid_rate": 55.0,
            "max_injection_rate": 300.0,
            "max_rate_change": None,
            "allow_producer_to_injector_conversion": False,
        },
        "provider": {
            "type": "known_stub",
            "settings": {
                "cases": [
                    {
                        "match_controls": [{"well_id": "P1", "mode": "producer", "target_rate": 50.0}],
                        "points": [_point(50.0, 200.0)],
                    },
                    {
                        "match_controls": [{"well_id": "P1", "mode": "producer", "target_rate": 40.0}],
                        "points": [_point(40.0, 120.0)],
                    },
                    {
                        "match_controls": [{"well_id": "P1", "mode": "producer", "target_rate": 55.0}],
                        "points": [_point(55.0, 450.0)],
                    },
                    {
                        "match_controls": [{"well_id": "P1", "mode": "shut", "target_rate": 0.0}],
                        "points": [_point(0.0, 0.0)],
                    },
                ]
            },
        },
        "optimizer": {
            "beam_width": 2,
            "iterations": 1,
            "rate_step": 10.0,
            "regional_factors": [],
            "allow_conversion": False,
        },
        "risk": {
            "uncertainty_penalty": 0.0,
            "ood_penalty": 0.0,
            "trust_region_penalty": 0.0,
        },
        "mas": {"mode": "offline_deterministic"},
        "artifacts": {"output_root": str(output_root)},
    }


def test_phase1_offline_e2e_acceptance(tmp_path: Path) -> None:
    scenario_path = tmp_path / "scenario.json"
    scenario_path.write_text(json.dumps(_scenario_payload(tmp_path / "runs"), indent=2), encoding="utf-8")
    scenario = load_optimization_scenario(scenario_path)

    valid_provider = KnownStubTrajectoryProvider(
        (
            KnownTrajectoryCase(
                (WellControl("P1", WellMode.PRODUCER, 10),),
                Trajectory(
                    (
                        TrajectoryPoint(
                            date(2025, 1, 1),
                            "P1",
                            WellMode.PRODUCER,
                            wlpr=10,
                            womr=1,
                            monthly_liquid=310,
                            monthly_oil=31,
                        ),
                    ),
                    provider="fixture",
                    provenance=Provenance.SYNTHETIC_MOCK,
                ),
            ),
        )
    )
    invalid = Candidate(
        "hard-reject",
        ControlSchedule(
            (
                ScheduleStep(date(2025, 1, 1), (WellControl("P1", WellMode.PRODUCER, 10),)),
                ScheduleStep(date(2025, 2, 1), (WellControl("P1", WellMode.INJECTOR, 10),)),
            ),
            provenance=Provenance.SYNTHETIC_MOCK,
        ),
    )
    rejected = CandidateEvaluator(
        valid_provider,
        ConstraintEngine(ConstraintConfig(max_injection_rate=300, allow_producer_to_injector_conversion=False)),
        OfficialChddAdapter(),
    ).evaluate(invalid, FieldState(date(2025, 1, 1), ()))
    assert rejected.status is EvaluationStatus.REJECTED
    assert valid_provider.invocation_count == 0

    result = optimize_scenario(scenario)
    payload = result.payload
    assert payload["core_integration_ready"] is True
    assert payload["high_fidelity_verified"] is False
    assert payload["official_chdd_authority"] == "official-organizer-python"
    assert payload["selected"]["economic_value_status"] == "synthetic_mock_not_model_z"
    assert payload["selected"]["trajectory_provider"] == "known-stub-trajectory-provider"
    assert payload["selected"]["repairs"] == 1
    assert payload["selected"]["predicted_chdd_m"] > 0
    assert payload["selected"]["candidate_id"].startswith("phase1-known-stub-seed")
    assert payload["provider_invocation_count"] and payload["provider_invocation_count"] > 0
    assert payload["schedule_parseback"]["readable"]
    assert payload["schedule_parseback"]["supported_subset_match"]
    assert len(payload["traces"]) == 5
    assert result.schedule_path.is_file()
    assert result.report_path.is_file()
    assert result.manifest_path.is_file()
    parsed = ModelZScheduleParser().parse(result.schedule_path)
    controls = parsed.schedule.steps[0].controls
    assert controls[0].well_id == "P1"
    assert controls[0].target_rate == 55.0


def test_cli_optimize_scenario_runs_known_stub(tmp_path: Path, capsys) -> None:
    scenario_path = tmp_path / "scenario.json"
    scenario_path.write_text(json.dumps(_scenario_payload(tmp_path / "runs"), indent=2), encoding="utf-8")
    assert main(["optimize", "--scenario", str(scenario_path)]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["scenario_id"] == "phase1-known-stub"
    assert output["core_integration_ready"] is True
    assert output["high_fidelity_verified"] is False
    assert Path(output["schedule_path"]).is_file()

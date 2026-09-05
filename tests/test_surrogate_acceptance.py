from __future__ import annotations

from datetime import date, datetime, timezone
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from aios_track2.domain import Provenance, Trajectory, TrajectoryPoint, WellMode
from aios_track2.simulator import SimulatorStatus, TRAJECTORY_UNITS
from aios_track2.runtime import surrogate_acceptance as acceptance


REPO_ROOT = Path(__file__).resolve().parents[1]
CANONICAL = REPO_ROOT / "experiments" / "campaign" / "configs" / "baseline_real_initial_state_v1.json"


class FixtureProvider:
    name = "team_surrogate"
    provenance = Provenance.PREDICTED
    trajectory_units = TRAJECTORY_UNITS

    def __init__(self) -> None:
        self.invocation_count = 0

    def status(self) -> SimulatorStatus:
        return SimulatorStatus(True, False, self.provenance, "fixture artifact provider")

    def provider_metadata(self) -> dict[str, object]:
        return {
            "artifact_id": "vnext-fixture-001",
            "fidelity": "provisional_pretrain",
            "dataset_version": "fixture",
        }

    def predict(self, state, schedule) -> Trajectory:
        del state
        self.invocation_count += 1
        points = []
        for step in schedule.steps:
            for control in step.controls:
                rate = float(control.target_rate) if control.mode is WellMode.PRODUCER else 0.0
                injection = float(control.target_rate) if control.mode is WellMode.INJECTOR else 0.0
                points.append(
                    TrajectoryPoint(
                        step.date,
                        control.well_id,
                        control.mode,
                        wlpr=rate,
                        womr=rate * 0.5,
                        wwir=injection,
                        bhp=100.0,
                        thp=50.0,
                        monthly_liquid=rate * 30.0,
                        monthly_oil=rate * 10.0,
                        monthly_injection=injection * 30.0,
                        weff=1.0 if control.mode is not WellMode.SHUT else 0.0,
                    )
                )
        return Trajectory(
            tuple(points),
            provider=self.name,
            provenance=self.provenance,
            metadata={
                "provider_version": "fixture-v1",
                "model_version": "vnext-fixture-001",
                "dataset_version": "fixture",
                "units": dict(TRAJECTORY_UNITS),
            },
        )


def _identity(path: Path) -> dict[str, object]:
    return {
        "path": str(path.resolve()),
        "artifact_id": "vnext-fixture-001",
        "artifact_sha256": "fixture-sha256",
        "artifact_valid": True,
        "missing_files": [],
        "file_hashes": {},
        "manifest": {"artifact_id": "vnext-fixture-001"},
        "errors": [],
    }


def _optimizer_payload(preset: str, seed: int) -> dict[str, object]:
    width = 2 if preset == "benchmark_narrow" else 16
    return {
        "run_id": f"fixture-{preset}-{seed}",
        "baseline_chdd_m": 100.0,
        "optimized_chdd_m": 101.0 if width == 2 else 102.0,
        "delta_chdd_m": 1.0 if width == 2 else 2.0,
        "delta_chdd_percent": 1.0,
        "selected": {"candidate_id": "fixture-winner", "selected_wells": ["6"]},
        "trajectory_provider": "team_surrogate",
        "provider_status": {"provenance": "predicted"},
        "runtime_ms": 10.0,
        "schedule_hash": "fixture-schedule-hash",
        "official_chdd_authority": "official-organizer-python",
        "optimizer_diagnostics": {
            "budget_accounting": {
                "effective_evaluation_budget": 256,
                "max_discrete_candidates": width,
                "max_selected_wells": 1 if width == 2 else 2,
            },
            "generated_candidates": 9,
            "unique_candidates_after_dedup": 9,
            "candidates_admitted_to_evaluation": width,
            "evaluation_budget_used": width + 1,
            "sent_to_provider": width + 1,
            "chdd_evaluated": width + 1,
            "beam_width": 1,
            "iterations": 1,
            "budget_exhausted": False,
            "candidate_wells_considered": ["6"],
        },
    }


def test_artifact_validation_fails_closed_for_missing_model(tmp_path: Path) -> None:
    artifact = tmp_path / "candidate"
    artifact.mkdir()
    for name in ("manifest.json", "metrics.json", "model_config.json", "normalization.json", "runtime_context.json", "runtime_context.npz"):
        (artifact / name).write_bytes(b"{}")

    result = acceptance.validate_surrogate_artifact(artifact)

    assert result["artifact_valid"] is False
    assert "model_state_dict.pt" in result["missing_files"]


def test_acceptance_rejects_output_inside_artifact(tmp_path: Path) -> None:
    artifact = tmp_path / "candidate"
    artifact.mkdir()

    with pytest.raises(acceptance.SurrogateAcceptanceError, match="inside the artifact"):
        acceptance.run_surrogate_acceptance(
            artifact,
            output_root=artifact / "acceptance",
            artifact_validator=lambda _: _identity(artifact),
        )


def test_valid_fixture_runs_full_horizon_without_copying_weights(tmp_path: Path, monkeypatch) -> None:
    artifact = tmp_path / "candidate"
    artifact.mkdir()
    provider = FixtureProvider()

    def fake_optimize(scenario, **kwargs):
        del scenario
        return type(
            "Result",
            (),
            {"payload": _optimizer_payload(kwargs["search_preset"], 42)},
        )()

    monkeypatch.setattr(acceptance, "optimize_scenario", fake_optimize)
    report = acceptance.run_surrogate_acceptance(
        artifact,
        repo_root=tmp_path,
        scenario_path=CANONICAL,
        output_root=tmp_path / "acceptance",
        provider_factory=lambda _: provider,
        artifact_validator=lambda _: _identity(artifact),
        now=lambda: datetime(2026, 9, 5, tzinfo=timezone.utc),
    )

    output_dir = Path(report["output_dir"])
    assert report["full_horizon"]["accepted"] is True
    assert report["promotion_gate"]["flags"]["ARTIFACT_VALID"] is True
    assert report["promotion_gate"]["flags"]["SCHEMA_COMPATIBLE"] is True
    assert report["recommendation"] == "INCONCLUSIVE"
    assert provider.invocation_count == 1
    assert (output_dir / "acceptance_report.json").is_file()
    assert (output_dir / "acceptance_summary.md").is_file()
    assert (output_dir / "benchmark_results.jsonl").read_text(encoding="utf-8").count("\n") == 4
    assert not (output_dir / "model_state_dict.pt").exists()
    json.loads((output_dir / "acceptance_report.json").read_text(encoding="utf-8"))


def test_acceptance_rejects_nonfinite_trajectory(tmp_path: Path) -> None:
    artifact = tmp_path / "candidate"
    artifact.mkdir()

    class NonFiniteProvider(FixtureProvider):
        def predict(self, state, schedule):
            del state, schedule
            point = SimpleNamespace(
                date=date(2007, 1, 1),
                well_id="1",
                mode=WellMode.PRODUCER,
                wlpr=float("nan"),
                womr=0.0,
                wwir=0.0,
                bhp=100.0,
                thp=50.0,
                monthly_liquid=0.0,
                monthly_oil=0.0,
                monthly_injection=0.0,
                weff=1.0,
            )
            return SimpleNamespace(
                points=(point,),
                provider=self.name,
                provenance=self.provenance,
                metadata={
                    "provider_version": "fixture-v1",
                    "model_version": "fixture",
                    "dataset_version": "fixture",
                    "units": dict(TRAJECTORY_UNITS),
                },
            )

    report = acceptance.run_surrogate_acceptance(
        artifact,
        repo_root=tmp_path,
        scenario_path=CANONICAL,
        output_root=tmp_path / "acceptance",
        provider_factory=lambda _: NonFiniteProvider(),
        artifact_validator=lambda _: _identity(artifact),
    )

    assert report["full_horizon"]["accepted"] is False
    assert report["promotion_gate"]["recommendation"] == "INCONCLUSIVE"
    assert any("not finite numeric" in error for error in report["errors"])


def test_predicted_ranking_never_auto_promotes() -> None:
    gate = acceptance._gate(
        artifact_valid=True,
        schema_compatible=True,
        full_horizon=True,
        runtime_acceptable=True,
        benchmark_executed=True,
        hard_negatives_executed=True,
        ranking=True,
        false_positives=True,
        no_major_regression=True,
    )

    assert gate["flags"]["RANKING_BETTER_OR_EQUAL"] is True
    assert gate["flags"]["PHYSICAL_VERIFICATION_REQUIRED"] is True
    assert gate["recommendation"] == "HOLD"

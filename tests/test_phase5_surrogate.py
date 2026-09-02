from __future__ import annotations

from dataclasses import replace
from datetime import date
import json
from pathlib import Path
import shutil

import pytest

from aios_track2.domain import FieldState, WellMode
from aios_track2.runtime import load_optimization_scenario, optimize_scenario
from aios_track2.runtime.providers import build_trajectory_provider, trajectory_provider_catalog
from aios_track2.simulator import (
    ProviderSchemaError,
    SurrogateArtifactSchemaError,
    SurrogateArtifactUnavailableError,
    TrajectoryValidator,
)
from aios_track2.runtime.scenario import ProviderConfig


ARTIFACT = Path(
    "artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42"
)
ROLLBACK_ARTIFACT = Path("artifacts/team_surrogate/model_z_opm_densityfix_wellst_seed42_artifact")


def _scenario(tmp_path: Path):
    scenario = load_optimization_scenario("configs/kt2_surrogate_demo.json")
    return replace(scenario, artifacts=replace(scenario.artifacts, output_root=tmp_path / "runs"))


def test_team_surrogate_is_registered_and_config_is_inventory_compatible() -> None:
    catalog = {item["type"]: item for item in trajectory_provider_catalog(Path.cwd())}
    assert "team_surrogate" in catalog
    scenario = load_optimization_scenario("configs/kt2_surrogate_demo.json")
    assert scenario.provider.type == "team_surrogate"
    assert len(scenario.baseline_schedule.well_ids) == 103
    assert len(scenario.initial_state.wells) == 103
    assert scenario.baseline_schedule.steps[0].date == date(2007, 1, 1)


@pytest.mark.skipif(not ARTIFACT.is_dir(), reason="attached surrogate artifact is local and ignored")
def test_attached_artifact_loads_and_validates_trajectory() -> None:
    provider = build_trajectory_provider(
        ProviderConfig("team_surrogate", {"artifact_path": str(ARTIFACT), "device": "cpu"})
    )
    scenario = load_optimization_scenario("configs/kt2_surrogate_demo.json")
    trajectory = provider.predict(scenario.initial_state, scenario.baseline_schedule)
    report = TrajectoryValidator().validate(
        trajectory,
        expected_well_ids=scenario.baseline_schedule.well_ids,
        expected_dates=tuple(step.date for step in scenario.baseline_schedule.steps),
        expected_provider=provider.name,
        expected_provenance=provider.provenance,
        expected_units=provider.trajectory_units,
    )
    assert report.valid
    assert len(trajectory.points) == 103 * 4
    assert trajectory.provenance.value == "predicted"
    assert provider.provider_metadata()["static_feature_count"] == 17
    assert provider.provider_metadata()["initial_feature_count"] == 8
    assert provider.provider_metadata()["control_feature_count"] == 7
    assert provider.provider_metadata()["target_count"] == 8
    assert trajectory.metadata["artifact_id"] == "wellst-v1-ec95df7f7c95"
    assert trajectory.metadata["dataset_version"] == "model-z-opm-reconciled-plus-pilot-20260902-unique01-04"
    assert trajectory.metadata["fidelity"] == "provisional_pretrain"
    for point in trajectory.points:
        if point.mode is WellMode.PRODUCER:
            assert point.wwir == 0.0 and point.monthly_injection == 0.0 and point.weff == 1.0
        elif point.mode is WellMode.INJECTOR:
            assert point.wlpr == 0.0 and point.monthly_oil == 0.0 and point.weff == 1.0
        else:
            assert point.wlpr == point.womr == point.wwir == 0.0 and point.weff == 0.0


@pytest.mark.skipif(not ARTIFACT.is_dir(), reason="attached surrogate artifact is local and ignored")
def test_surrogate_runs_through_candidate_evaluator_chdd_and_artifacts(tmp_path: Path) -> None:
    result = optimize_scenario(_scenario(tmp_path))
    payload = result.to_dict()
    assert payload["accepted_by_pipeline"] is True
    assert payload["trajectory_provider"] == "team_surrogate"
    assert payload["trajectory_validated"] is True
    assert payload["provider_status"]["artifact"]["artifact_id"] == "wellst-v1-ec95df7f7c95"
    assert payload["official_chdd_authority"] == "official-organizer-python"
    assert payload["baseline_npv_m"] is not None
    assert payload["optimized_npv_m"] is not None
    assert payload["delta_npv_m"] == pytest.approx(payload["optimized_npv_m"] - payload["baseline_npv_m"])
    assert payload["schedule_parseback"]["supported_subset_match"] is True
    assert result.schedule_path.is_file()
    assert result.report_path.is_file()
    assert result.manifest_path.is_file()
    json.loads(result.report_path.read_text(encoding="utf-8"))


def test_missing_artifact_fails_with_typed_error(tmp_path: Path) -> None:
    with pytest.raises(SurrogateArtifactUnavailableError) as error:
        build_trajectory_provider(ProviderConfig("team_surrogate", {"artifact_path": str(tmp_path / "missing")}))
    assert error.value.code == "SURROGATE_ARTIFACT_UNAVAILABLE"


@pytest.mark.skipif(not ARTIFACT.is_dir(), reason="attached surrogate artifact is local and ignored")
def test_corrupt_checkpoint_fails_closed(tmp_path: Path) -> None:
    corrupted = tmp_path / "artifact"
    shutil.copytree(ARTIFACT, corrupted)
    checkpoint = corrupted / "model_state_dict.pt"
    checkpoint.write_bytes(checkpoint.read_bytes() + b"corrupt")
    with pytest.raises(SurrogateArtifactSchemaError) as error:
        build_trajectory_provider(ProviderConfig("team_surrogate", {"artifact_path": str(corrupted)}))
    assert "checkpoint sha256 mismatch" in str(error.value)


@pytest.mark.skipif(not ARTIFACT.is_dir(), reason="attached surrogate artifact is local and ignored")
def test_surrogate_rejects_wrong_runtime_inventory() -> None:
    provider = build_trajectory_provider(
        ProviderConfig("team_surrogate", {"artifact_path": str(ARTIFACT), "device": "cpu"})
    )
    scenario = load_optimization_scenario("configs/kt2_surrogate_demo.json")
    wrong_state = FieldState(scenario.initial_state.date, scenario.initial_state.wells[:-1])
    with pytest.raises(ProviderSchemaError):
        provider.predict(wrong_state, scenario.baseline_schedule)


@pytest.mark.skipif(not ARTIFACT.is_dir(), reason="attached surrogate artifact is local and ignored")
def test_surrogate_is_visible_and_runnable_through_experiment_api(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from aios_track2.api.server import create_app

    client = TestClient(create_app(repo_root=Path.cwd(), output_root=tmp_path))
    providers = {item["type"]: item for item in client.get("/api/providers").json()}
    assert providers["team_surrogate"]["available"] is True
    response = client.post(
        "/api/runs",
        json={
            "scenario": "kt2_surrogate_demo.json",
            "trajectory_provider": "team_surrogate",
            "mas_enabled": False,
            "optimization_budget": 4,
            "seed": 42,
            "search_profile": "conservative",
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["provider_status"]["artifact"]["artifact_id"] == "wellst-v1-ec95df7f7c95"
    assert payload["real_surrogate_e2e_ready"] is True
    assert client.get(f"/api/runs/{payload['run_id']}/schedule").status_code == 200
    assert "model_state_dict" not in client.get("/").text


@pytest.mark.skipif(not ROLLBACK_ARTIFACT.is_dir(), reason="rollback surrogate artifact is local and ignored")
def test_previous_artifact_remains_available_for_rollback() -> None:
    provider = build_trajectory_provider(
        ProviderConfig("team_surrogate", {"artifact_path": str(ROLLBACK_ARTIFACT), "device": "cpu"})
    )
    assert provider.provider_metadata()["artifact_id"] == "wellst-v1-48c39a794613"

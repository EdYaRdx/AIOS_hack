from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path

import pytest

from aios_track2.api.server import ExperimentService, create_app
from aios_track2.runtime import load_optimization_scenario


ROOT = Path(__file__).resolve().parents[1]
CANONICAL = ROOT / "experiments" / "campaign" / "configs" / "baseline_real_initial_state_v1.json"
ARTIFACT = ROOT / "artifacts" / "team_surrogate" / "model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42"


def test_public_provider_catalog_does_not_expose_absolute_artifact_paths(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    client = TestClient(create_app(repo_root=ROOT, output_root=tmp_path / "runs"))
    providers = client.get("/api/providers").json()
    surrogate = next(item for item in providers if item["type"] == "team_surrogate")
    assert surrogate["artifact_path"] is None or not Path(surrogate["artifact_path"]).is_absolute()
    assert str(ROOT) not in json.dumps(providers)


def test_provider_inspector_degrades_on_corrupt_model_config(tmp_path: Path) -> None:
    artifact = tmp_path / "artifact"
    artifact.mkdir()
    (artifact / "manifest.json").write_text(
        json.dumps({"artifact_id": "test-artifact", "metadata": {"fidelity": "provisional_pretrain"}}),
        encoding="utf-8",
    )
    (artifact / "model_config.json").write_text("{not-json", encoding="utf-8")
    service = ExperimentService(ROOT, tmp_path / "runs")
    payload = service._provider_inspector_status(
        {"type": "team_surrogate", "available": True, "artifact_path": str(artifact)}
    )
    assert payload["artifact"]["artifact_id"] == "test-artifact"
    assert payload["artifact"]["prediction_mode"] == "unknown"


def test_generic_api_failure_does_not_expose_exception_detail(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    client = TestClient(create_app(repo_root=ROOT, output_root=tmp_path / "runs"))
    service = client.app.state.experiment_service

    def fail(**_: object) -> dict[str, object]:
        raise RuntimeError("C:/private/local/path/secret-value")

    service.run = fail
    response = client.post("/api/runs", json={"scenario": "phase1-known-stub"})
    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "RUN_FAILED",
        "message": "run failed",
        "detail_type": "RuntimeError",
    }
    assert "secret-value" not in response.text


def test_run_report_records_checkout_code_head(tmp_path: Path) -> None:
    from aios_track2.runtime import optimize_scenario

    scenario = load_optimization_scenario(ROOT / "configs" / "phase1.known_stub.json")
    scenario = replace(scenario, artifacts=replace(scenario.artifacts, output_root=tmp_path / "runs", top_k=1))
    result = optimize_scenario(scenario)
    assert result.payload["code_head"]
    assert result.payload["code_head"] == result.report.code_head


def test_phase13_scope_evidence_is_machine_readable() -> None:
    path = ROOT / "experiments" / "phase13" / "search_scope_experiment.json"
    assert path.is_file()
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["physical_model_evaluated"] is False
    assert [item["max_selected_wells"] for item in payload["scope_values"]] == [2, 5, 8, 12]
    assert payload["scope_values"][0]["selected_wells"] == ["6", "76"]
    assert len(payload["scope_values"][1]["selected_wells"]) == 5
    assert payload["scope_values"][3]["raw_action_family_distribution"] == {
        "rate_plateau_change": 96,
        "stop": 12,
    }
    assert payload["interpretation"]["admission_order_effect"] is True
    assert payload["interpretation"]["optimizer_bug_found"] is False

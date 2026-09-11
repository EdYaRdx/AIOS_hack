from __future__ import annotations

import json
import hashlib
from pathlib import Path
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from aios_track2.api.server import ExperimentService, _html, build_status_payload, create_app
from aios_track2.data import ModelZScheduleParser
from aios_track2.runtime.physical import audit_schedule_controls, load_current_physical_incumbent
from aios_track2.runtime.packaging import build_submission


ROOT = Path(__file__).resolve().parents[1]


def test_phase19_status_exposes_h14_evidence_with_separate_claim_boundaries() -> None:
    payload = build_status_payload()
    h14 = payload["h14_evidence"]
    strict = h14["provisional_strict_opm"]

    assert h14["status"] == "AVAILABLE"
    assert strict["baseline_chdd_m"] == 11773.948156824054
    assert strict["candidate_chdd_m"] == 11918.286708230084
    assert strict["delta_chdd_m"] == 144.3385514060301
    assert strict["uplift_percent"] == 1.2259146166052466
    assert strict["reproduction_count"] == 2
    assert strict["reproduction_absolute_diff"] == 0.0
    assert h14["organizer_reference"] == {
        "label": "ORGANIZER_REFERENCE",
        "status": "NOT_CONFIRMED",
        "organizer_native_confirmed": False,
    }
    assert h14["control_summary"]["well_id"] == "6"
    assert h14["control_summary"]["candidate_rate"] == 200.0
    assert all(not Path(source).is_absolute() for source in h14["sources"])
    assert payload["physical_verification"]["stored_h14_status"] == "AVAILABLE"
    assert payload["physical_verification"]["stored_h14_evidence_available"] is True
    assert isinstance(payload["physical_verification"]["current_replay_executable"], bool)
    assert str(ROOT) not in json.dumps(payload)
    assert "POLZA_API_KEY" not in json.dumps(payload)
    assert payload["artifact_delivery"]["required_ready"] is True
    assert payload["artifact_delivery"]["checks"][0]["status"] == "ready"

    current = payload["physical_incumbent"]
    current_strict = current["provisional_strict_opm"]
    assert current["status"] == "AVAILABLE"
    assert current["incumbent_id"] == "R1-W6-RATE195"
    assert current["display_name"] == "well 6 injector RATE195"
    assert current_strict["candidate_chdd_m"] == 11919.928708790138
    assert current_strict["delta_chdd_m"] == 145.98055196608402
    assert current_strict["reproduction_count"] == 2
    assert current_strict["reproduction_absolute_diff"] == 0.0
    assert current["control_summary"]["well_id"] == "6"
    assert current["control_summary"]["role"] == "injector"
    assert current["control_summary"]["candidate_rate"] == 195.0
    assert current["schedule"]["sha256"] == "001334e2bf32e9583e2a65605fd4e7cf25990574a09f15c9b31fdedf8ec5257b"
    assert current["fidelity"] == "provisional_strict_opm"
    assert current["historical_incumbent_id"] == "H14-001"
    assert payload["flags"]["NUMERICAL_SEARCH_RUNTIME_READY"] is True
    assert payload["flags"]["PHYSICALLY_CALIBRATED_ACQUISITION_READY"] is False
    assert payload["flags"]["MAS_PHYSICAL_VALUE_SUPPORTED"] is False
    assert payload["flags"]["MULTIWELL_PRODUCTION_READY"] is False


def test_phase19_current_incumbent_schedule_identity_and_parseback() -> None:
    manifest = load_current_physical_incumbent(ROOT)
    relative = manifest["schedule"]["relative_path"]
    schedule_path = ROOT / relative

    assert hashlib.sha256(schedule_path.read_bytes()).hexdigest() == manifest["schedule"]["sha256"]
    parsed = ModelZScheduleParser().parse(schedule_path)
    assert len(parsed.schedule.steps) == 224
    assert parsed.schedule.steps[0].date.isoformat() == "2007-01-01"
    assert parsed.schedule.steps[-1].date.isoformat() == "2025-08-01"
    assert len({control.well_id for step in parsed.schedule.steps for control in step.controls}) == 103
    well6 = [
        control
        for step in parsed.schedule.steps
        for control in step.controls
        if control.well_id == "6"
    ]
    assert well6
    assert {control.mode.value for control in well6} == {"injector"}
    assert {control.target_rate for control in well6} == {195.0}

    audit = audit_schedule_controls(
        ROOT / "external/organizer/model_z/original/extracted/Model_Z/Model_Z_sch.inc",
        schedule_path,
    )
    assert audit["intended_controls"]["requested_candidate_rate"] == 195.0


def test_phase19_ui_labels_predicted_physical_reference_and_agent_trace() -> None:
    html = _html().decode("utf-8")

    for marker in (
        "PREDICTED_SURROGATE",
        "PROVISIONAL_STRICT_OPM",
        "ORGANIZER_REFERENCE",
        "H14-001",
        "current().provisional_strict_opm",
        "s?.physical_incumbent?.provisional_strict_opm",
        "Current physical registry",
        "h14-evidence-panel",
        "Stored physical evidence",
        "Current replay capability",
        "Trajectory runtime",
        "MAS trace / Agent trace",
        "Reproduction",
        "descriptive, non-causal",
    ):
        assert marker in html
    assert "POLZA_API_KEY" not in html


def test_phase19_api_rejects_outside_scenarios_and_keeps_run_ids_safe(tmp_path: Path) -> None:
    service = ExperimentService(ROOT, tmp_path / "runs")
    for value in ("C:/outside.json", "..\\outside.json", "/tmp/outside.json"):
        try:
            service.resolve_scenario(value)
        except ValueError as exc:
            assert "outside the config catalog" in str(exc)
        else:
            raise AssertionError("outside scenario was accepted")

    client = TestClient(create_app(repo_root=ROOT, output_root=tmp_path / "api-runs"))
    response = client.post("/api/runs", json={"scenario": "C:/outside.json"})
    assert response.status_code == 404
    assert response.json()["detail"] == {
        "code": "SCENARIO_NOT_FOUND",
        "message": "scenario not found",
    }
    assert client.get("/api/runs/../etc").status_code in {404, 405}


def test_phase19_offline_user_walk_creates_report_trace_and_schedule(tmp_path: Path) -> None:
    client = TestClient(create_app(repo_root=ROOT, output_root=tmp_path / "runs"))
    response = client.post(
        "/api/runs",
        json={
            "scenario": "phase1-known-stub",
            "trajectory_provider": "known_stub",
            "mas_enabled": False,
            "seed": 42,
            "optimization_budget": 1,
            "search_width": 1,
            "search_profile": "normal",
        },
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    run_id = payload["run_id"]
    assert payload["validation_status"] == "NOT_VALIDATION_READY"
    assert payload["economics"]["predicted"]["baseline"]["basis"]["authority"] == (
        "OfficialChddAdapter/Official CHDD"
    )
    assert client.get(f"/api/runs/{run_id}").status_code == 200
    assert client.get(f"/api/runs/{run_id}/trace").status_code == 200
    schedule = client.get(f"/api/runs/{run_id}/schedule")
    assert schedule.status_code == 200
    assert "AIOS Track 2 generated schedule" in schedule.text
    assert any(item["run_id"] == run_id for item in client.get("/api/runs").json())


def test_phase19_unavailable_provider_is_rejected_before_runtime(monkeypatch, tmp_path: Path) -> None:
    import aios_track2.api.server as server_module

    monkeypatch.setattr(
        server_module.ExperimentService,
        "providers",
        lambda self: [
            {"type": "known_stub", "available": True},
            {"type": "synthetic_mock", "available": True},
            {
                "type": "team_surrogate",
                "available": False,
                "detail": "artifact delivery contract is not ready: hash_mismatch",
            },
        ],
    )
    client = TestClient(create_app(repo_root=ROOT, output_root=tmp_path / "runs"))
    response = client.post(
        "/api/runs",
        json={"scenario": "baseline-real-initial-state-v1", "trajectory_provider": "team_surrogate"},
    )

    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "PROVIDER_UNAVAILABLE"
    assert "hash_mismatch" in response.json()["detail"]["message"]
    assert not list((tmp_path / "runs").glob("*/run_report.json"))


def test_phase19_physical_verification_rejects_unknown_incumbent(tmp_path: Path) -> None:
    client = TestClient(create_app(repo_root=ROOT, output_root=tmp_path / "runs"))
    response = client.post("/api/physical-verifications", json={"incumbent_id": "not-approved"})
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "PHYSICAL_INCUMBENT_NOT_APPROVED"


def test_phase19_current_physical_verification_uses_approved_incumbent_id(
    monkeypatch, tmp_path: Path
) -> None:
    app = create_app(repo_root=ROOT, output_root=tmp_path / "runs")
    client = TestClient(app)
    service = app.state.physical_verification_service
    monkeypatch.setattr(service, "capability", lambda: {"executable": False, "reasons": ["docker_missing"]})

    response = client.post("/api/physical-verifications", json={"incumbent_id": "R1-W6-RATE195"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "BLOCKED"
    assert payload["candidate_id"] == "R1-W6-RATE195"
    assert payload["verification_id"].startswith("r1-w6-rate195-")
    request = next((tmp_path / "physical_verifications").glob("*/verification_request.json")).read_text(encoding="utf-8")
    assert '"incumbent_id": "R1-W6-RATE195"' in request


def test_phase19_provider_catalog_fails_closed_on_declared_hash_mismatch(monkeypatch, tmp_path: Path) -> None:
    import aios_track2.runtime.providers as provider_module

    artifact = tmp_path / "artifacts" / "team_surrogate" / "model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42"
    artifact.mkdir(parents=True)
    for name in provider_module._SURROGATE_REQUIRED_FILES:
        (artifact / name).write_bytes(b"{}" if name.endswith(".json") else b"checkpoint")
    (artifact / "manifest.json").write_text(
        json.dumps({"artifact_id": "wellst-v1-test", "checkpoint_sha256": "00" * 32}),
        encoding="utf-8",
    )
    monkeypatch.setattr(
        provider_module,
        "check_artifacts",
        lambda _root: {
            "checks": [{"install_path": provider_module.DEFAULT_TEAM_SURROGATE_ARTIFACT.as_posix(), "status": "hash_mismatch"}]
        },
    )

    catalog = {item["type"]: item for item in provider_module.trajectory_provider_catalog(tmp_path)}
    assert catalog["team_surrogate"]["available"] is False
    assert "hash mismatch" in str(catalog["team_surrogate"]["detail"])


def test_phase19_concurrent_run_ids_and_output_directories_are_distinct(monkeypatch, tmp_path: Path) -> None:
    import aios_track2.api.server as server_module

    def fake_optimize(scenario, *, search_preset):
        return SimpleNamespace(
            to_dict=lambda: {
                "run_id": scenario.run_id,
                "scenario_id": scenario.scenario_id,
                "trajectory_provider": scenario.provider.type,
                "mas_enabled": False,
                "seed": scenario.optimizer.seed,
                "baseline_npv_m": 0.0,
                "optimized_npv_m": 0.0,
                "delta_npv_m": 0.0,
                "optimizer_diagnostics": {"budget_accounting": {}},
            }
        )

    monkeypatch.setattr(server_module, "optimize_scenario", fake_optimize)
    service = ExperimentService(ROOT, tmp_path / "runs")

    def run_once() -> str:
        return service.run(
            scenario_spec="phase1-known-stub",
            trajectory_provider="known_stub",
            mas_enabled=False,
            seed=42,
            optimization_budget=1,
            search_width=1,
            search_preset=None,
            search_profile="normal",
            llm_model=None,
            llm_provider=None,
            routing_mode=None,
        )["run_id"]

    with ThreadPoolExecutor(max_workers=4) as pool:
        run_ids = list(pool.map(lambda _: run_once(), range(4)))

    assert len(set(run_ids)) == 4
    assert all((tmp_path / "runs" / run_id).parent == tmp_path / "runs" for run_id in run_ids)
    assert len(service.history()) == 4


def test_phase19_release_package_contains_operational_evidence(tmp_path: Path) -> None:
    result = build_submission(output=tmp_path / "submission.zip")
    names = {item["path"] for item in result.manifest["files"]}

    assert "experiments/phase19/final_status.md" in names
    assert "experiments/phase19/failure_matrix.json" in names
    assert "experiments/phase19/evaluator_walkthrough.md" in names


def test_phase19_dockerfile_carries_h14_evidence_manifests() -> None:
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")

    assert "experiments/phase17/golden_physical_incumbent.json" in dockerfile
    assert "experiments/phase17/product_reproduction.json" in dockerfile
    assert "experiments/physical_optimization_campaign/physical_incumbent.json" in dockerfile
    assert "experiments/physical_optimization_campaign/candidate_materialization.json" in dockerfile
    assert "experiments/physical_optimization_campaign/schedules/R1-W6-RATE195.inc" in dockerfile

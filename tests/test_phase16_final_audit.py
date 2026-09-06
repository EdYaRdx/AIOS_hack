import json
from pathlib import Path

from fastapi.testclient import TestClient

from aios_track2.api.server import create_app
from aios_track2.runtime.packaging import build_submission


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "experiments" / "phase16" / "final_claim_manifest.json"


def test_phase16_claim_manifest_is_machine_readable_and_keeps_claims_separate() -> None:
    payload = json.loads(MANIFEST.read_text(encoding="utf-8"))

    assert payload["schema_version"] == "aios.track2.phase16.final-claim-manifest.v1"
    assert payload["canonical_predicted"]["repeatability"] == {
        "same_logical_schedule": True,
        "same_schedule_bytes": True,
        "same_selected_candidate": True,
        "same_scores": True,
        "physical_replay_verified": False,
    }
    assert payload["claim_contract"]["predicted_best"]["allowed"] is True
    assert payload["claim_contract"]["high_fidelity_model_z"]["allowed"] is False
    assert payload["claim_contract"]["submission_npv"]["allowed"] is False
    assert payload["physical_provisional_evidence"]["product_path_reproduction_in_phase16"] == "BLOCKED"
    assert payload["readiness_flags"]["OFFICIAL_CHDD_AUTHORITY_PRESERVED"] is True
    assert payload["readiness_flags"]["SUBMISSION_READY_NOW"] is False


def test_phase16_api_rejects_unknown_runs_scenarios_and_extra_request_fields(tmp_path: Path) -> None:
    client = TestClient(create_app(repo_root=ROOT, output_root=tmp_path / "runs"))

    unknown_run = client.get("/api/runs/phase16-does-not-exist")
    assert unknown_run.status_code == 404
    assert unknown_run.json()["detail"] == {
        "code": "RUN_NOT_FOUND",
        "message": "run not found",
    }

    unknown_scenario = client.get("/api/scenarios/not-in-catalog")
    assert unknown_scenario.status_code == 404
    assert unknown_scenario.json()["detail"] == {
        "code": "SCENARIO_NOT_FOUND",
        "message": "scenario not found",
    }

    malformed = client.post(
        "/api/runs",
        json={"scenario": "phase1-known-stub", "unexpected": "rejected"},
    )
    assert malformed.status_code == 422
    assert malformed.json()["detail"] == {
        "code": "REQUEST_INVALID",
        "message": "invalid run request",
    }


def test_phase16_public_surfaces_do_not_expose_secrets_or_absolute_paths(tmp_path: Path) -> None:
    client = TestClient(create_app(repo_root=ROOT, output_root=tmp_path / "runs"))

    status = client.get("/api/status")
    providers = client.get("/api/providers")
    html = client.get("/")

    assert status.status_code == providers.status_code == html.status_code == 200
    assert "POLZA_API_KEY" not in status.text
    assert "POLZA_API_KEY" not in providers.text
    assert "POLZA_API_KEY" not in html.text
    assert str(ROOT) not in providers.text


def test_phase16_submission_package_contains_current_evidence_and_canonical_metadata(tmp_path: Path) -> None:
    result = build_submission(output=tmp_path / "submission.zip")
    manifest = result.manifest
    names = {item["path"] for item in manifest["files"]}

    assert "docs/phase16_final_review.md" in names
    assert "docs/phase16_requirements_matrix.md" in names
    assert "experiments/phase16/final_claim_manifest.json" in names
    assert "experiments/campaign/configs/baseline_real_initial_state_v1.json" in names
    assert "baseline-real-initial-state-v1" in manifest["scenario_ids"]
    assert "team_surrogate" in manifest["provider_types"]

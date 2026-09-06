from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from aios_track2.api.server import create_app
from aios_track2.runtime import (
    OPM_IMAGE,
    OPM_VERSION,
    OpmReplayRecord,
    PhysicalVerificationError,
    PhysicalVerificationService,
    audit_schedule_controls,
    check_artifacts,
    load_golden_physical_manifest,
)
from aios_track2.runtime.physical import _sha256 as physical_hash
from aios_track2.runtime.packaging import build_submission


ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "experiments" / "phase17" / "golden" / "H14-001-consensus-injector-6-rate-200.inc"
BASE = ROOT / "external" / "organizer" / "model_z" / "original" / "extracted" / "Model_Z" / "Model_Z_sch.inc"


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_golden_manifest_and_control_semantics_are_identity_safe() -> None:
    manifest = load_golden_physical_manifest(ROOT)
    assert manifest["incumbent_id"] == "H14-001"
    assert manifest["candidate_id"] == "H14-001-consensus-injector-6-rate-200"
    assert manifest["scenario_id"] == "baseline-real-initial-state-v1"
    assert manifest["schedule"]["sha256"] == _hash(GOLDEN)
    assert manifest["initial_state"]["date"] == "2007-01-01"
    assert manifest["expected_result"]["official_chdd_m"] == pytest.approx(11918.286708230084)

    audit = audit_schedule_controls(BASE, GOLDEN)
    assert audit["changed_control_count"] == 186
    assert audit["changed_wells"] == ["6"]
    assert audit["parsed_controls"]["first_change"]["after"]["target_rate"] == 200.0
    assert audit["parsed_controls"]["last_change"]["before"]["target_rate"] == 160.0
    assert audit["intended_controls"]["control_mode"] == "RATE"
    assert audit["intended_controls"]["candidate_rates_observed"] == [200.0]


def test_physical_service_accepts_only_manifest_approved_golden(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    service = PhysicalVerificationService(ROOT, tmp_path)
    with pytest.raises(PhysicalVerificationError) as exc_info:
        service._validate_id("../../outside")
    assert exc_info.value.code == "PHYSICAL_VERIFICATION_ID_INVALID"

    monkeypatch.setattr(service, "capability", lambda: {"executable": True, "reasons": []})

    def fake_replay(schedule: Path, record: Path, **kwargs: object) -> OpmReplayRecord:
        assert schedule == GOLDEN.resolve()
        assert kwargs["candidate_id"] == "H14-001-consensus-injector-6-rate-200"
        return OpmReplayRecord(
            candidate_id="H14-001-consensus-injector-6-rate-200",
            schedule_hash="8c68b9c7f1451e70a68c0eb783bdc727cefbf74983c685b4b2b2f4f8a5242960",
            simulator_name="strict-opm-flow",
            simulator_version=OPM_VERSION,
            input_identity={"product_schedule_sha256": _hash(GOLDEN)},
            runtime_s=1.0,
            success=True,
            trajectory_output_identity={"path": str(tmp_path / "labels")},
            official_chdd_m=11918.286708230084,
            baseline_chdd_m=11773.948156824054,
            delta_chdd_m=144.3385514060301,
            uplift_percent=1.2259146166052466,
            constraint_result={"status": "unknown"},
            fidelity="provisional_strict_opm",
            evidence_source="local_strict_opm",
            confirmed_improvement=True,
        )

    import aios_track2.runtime.physical as physical

    monkeypatch.setattr(physical, "run_upstream_strict_opm_replay", fake_replay)
    result = service.verify_golden(timeout_seconds=60)
    assert result.status == "SUCCEEDED"
    assert result.official_chdd_m == pytest.approx(11918.286708230084)
    assert result.control_semantics["changed_control_count"] == 186
    assert service.get(result.verification_id)["status"] == "SUCCEEDED"
    assert str(tmp_path) not in json.dumps(service.get(result.verification_id))


def test_physical_service_blocks_when_strict_opm_is_unavailable(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    service = PhysicalVerificationService(ROOT, tmp_path)
    monkeypatch.setattr(service, "capability", lambda: {"executable": False, "reasons": ["docker_missing"]})
    result = service.verify_golden(timeout_seconds=60)
    assert result.status == "BLOCKED"
    assert result.failure_code == "STRICT_OPM_UNAVAILABLE"
    assert result.official_chdd_m is None


def test_api_exposes_safe_physical_capability_and_rejects_arbitrary_inputs(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    client = TestClient(create_app(repo_root=ROOT, output_root=tmp_path / "runs"))
    capability = client.get("/api/physical-verifications/capability")
    assert capability.status_code == 200
    assert capability.json()["docker_image"] == OPM_IMAGE

    invalid = client.post("/api/physical-verifications", json={"incumbent_id": "outside"})
    assert invalid.status_code == 422
    assert client.get("/api/physical-verifications/../../outside").status_code in {404, 400}


def test_api_returns_product_physical_result_without_host_paths(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from fastapi.testclient import TestClient
    from aios_track2.runtime import PhysicalVerificationResult

    app = create_app(repo_root=ROOT, output_root=tmp_path / "runs")
    service = app.state.physical_verification_service
    monkeypatch.setattr(
        service,
        "verify_golden",
        lambda **_: PhysicalVerificationResult(
            verification_id="h14-001-test",
            status="SUCCEEDED",
            verification_level="PROVISIONAL_STRICT_OPM",
            candidate_id="H14-001-consensus-injector-6-rate-200",
            scenario_id="baseline-real-initial-state-v1",
            schedule_hash="schedule",
            replay_hash="replay",
            official_chdd_m=11918.0,
            baseline_chdd_m=11773.0,
            delta_chdd_m=145.0,
            uplift_percent=1.2,
            runtime_s=1.0,
            control_semantics={"changed_control_count": 186},
            provenance={"path": str(tmp_path / "private")},
            diagnostics={"path": str(tmp_path / "private")},
        ),
    )
    response = TestClient(app).post("/api/physical-verifications", json={"incumbent_id": "H14-001"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "SUCCEEDED"
    assert str(tmp_path) not in json.dumps(payload)


def test_artifact_delivery_contract_is_present_and_local_status_is_ready() -> None:
    status = check_artifacts(ROOT)
    assert status["required_ready"] is True
    assert status["checks"][0]["artifact_id"] == "wellst-v1-ec95df7f7c95"


def test_replay_identity_files_have_cross_platform_line_ending_policy() -> None:
    attributes = (ROOT / ".gitattributes").read_text(encoding="utf-8")
    assert "*.csv text eol=lf" in attributes
    assert "*.json text eol=lf" in attributes
    assert "*.inc text eol=lf" in attributes


def test_text_identity_hash_is_stable_across_line_endings(tmp_path: Path) -> None:
    path = tmp_path / "schedule.inc"
    path.write_bytes(b"A\r\nB\r\n")
    assert physical_hash(path) == hashlib.sha256(b"A\nB\n").hexdigest()


def test_phase17_release_evidence_contains_totals_and_decomposition() -> None:
    payload = json.loads((ROOT / "experiments" / "phase17" / "product_reproduction.json").read_text(encoding="utf-8"))
    totals = payload["trajectory_totals_comparison"]
    assert totals["comparison_status"] == "exact_match"
    assert totals["scored_rows"] == 103
    assert totals["scored_cumulative_totals"]["oil"] == pytest.approx(5484452.094791)
    decomposition = payload["economic_decomposition"]
    assert decomposition["authority"] == "OfficialChddAdapter/Official CHDD"
    assert decomposition["status"] == "descriptive_official_decomposition_not_causal"
    assert decomposition["delta"]["chdd_m"] == pytest.approx(144.3385514060301)
    claims = json.loads((ROOT / "experiments" / "phase17" / "final_claim_manifest.json").read_text(encoding="utf-8"))
    assert len(claims["release"]["RELEASE_PACKAGE_SHA256"]) == 64


def test_phase17_package_contains_checkout_identity_policy(tmp_path: Path) -> None:
    result = build_submission(output=tmp_path / "submission.zip")
    assert ".gitattributes" in {item["path"] for item in result.manifest["files"]}

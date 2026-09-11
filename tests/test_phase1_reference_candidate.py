from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from fastapi.testclient import TestClient

from aios_track2.api.server import _html, create_app
from aios_track2.runtime import load_optimization_scenario, optimize_scenario
from aios_track2.runtime.physical import load_approved_physical_incumbent
from aios_track2.runtime.reference import ReferenceCandidate, load_reference_candidate


ROOT = Path(__file__).resolve().parents[1]


def test_reference_candidate_is_loaded_from_current_registry_and_immutable() -> None:
    reference = load_reference_candidate(ROOT)

    assert isinstance(reference, ReferenceCandidate)
    assert reference.candidate_id == "R1-W6-RATE195"
    assert reference.physical_chdd == 11919.928708790138
    assert reference.physical_delta == 145.98055196608402
    assert reference.physical_uplift == 1.2398606654427577
    assert reference.schedule_sha256 == "001334e2bf32e9583e2a65605fd4e7cf25990574a09f15c9b31fdedf8ec5257b"
    assert reference.replay_status == "LOCAL_STRICT_OPM_REPRODUCED_2_OF_2"
    assert reference.reproduction_count == 2
    assert reference.evidence_source == "current_physical_incumbent_registry"
    assert reference.to_dict()["verified_physical_score"] == reference.physical_chdd
    assert reference.to_dict()["predicted_score"] is None
    assert reference.to_dict()["reproduction_count"] == 2
    with pytest.raises(TypeError):
        reference.controls["window"] = {}  # type: ignore[index]
    with pytest.raises(ValueError):
        replace(reference, candidate_state="PREDICTED")


def test_canonical_reference_is_distinct_from_historical_h14() -> None:
    current = load_reference_candidate(ROOT)
    historical = load_approved_physical_incumbent(ROOT, "H14-001")

    assert current.candidate_id != historical["candidate_id"]
    assert current.candidate_id == "R1-W6-RATE195"
    assert historical["incumbent_id"] == "H14-001"


def test_reference_is_injected_without_challenger_budget_or_promotion(tmp_path: Path) -> None:
    scenario = load_optimization_scenario(ROOT / "configs/phase1.known_stub.json")
    scenario = replace(scenario, artifacts=replace(scenario.artifacts, output_root=tmp_path / "runs"))

    payload = optimize_scenario(scenario).to_dict()
    reference = payload["verified_physical_incumbent"]
    pool = payload["candidate_pool"]
    accounting = payload["optimizer_diagnostics"]["budget_accounting"]

    assert reference["candidate_id"] == "R1-W6-RATE195"
    assert reference["candidate_state"] == "INCUMBENT"
    assert reference["challenger_budget_consumed"] is False
    assert reference["automatic_promotion"] is False
    assert reference["predicted_score"] is None
    assert reference["verified_physical_score"] == 11919.928708790138
    assert pool["reference_injected"] is True
    assert pool["reference_candidate_id"] == "R1-W6-RATE195"
    assert pool["reference_consumes_challenger_budget"] is False
    assert accounting["reference_challenger_budget_consumed"] is False
    assert accounting["reference_selected_well_slot_consumed"] is False
    assert payload["selected"]["candidate_id"] != "R1-W6-RATE195"
    assert payload["promotion_gate"]["automatic_promotion"] is False
    assert payload["promotion_gate"]["required_for_incumbent"] == "PHYSICAL_VERIFIED"


def test_ui_and_api_expose_score_separation_and_promotion_gate() -> None:
    html = _html().decode("utf-8")

    assert "Current predicted winner" in html
    assert "Current verified physical incumbent" in html
    assert "predicted_score" in html
    assert "verified_physical_score" in html
    assert "PHYSICAL_VERIFIED" in html
    assert "AUTOMATIC PROMOTION: OFF" in html
    assert "/api/physical-incumbent" in html or "verified_physical_incumbent" in html

    client = TestClient(create_app(repo_root=ROOT))
    response = client.get("/api/physical-incumbent")
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["candidate_id"] == "R1-W6-RATE195"
    assert payload["candidate_state"] == "INCUMBENT"
    assert payload["verified_physical_score"] == 11919.928708790138
    assert payload["reproduction_count"] == 2

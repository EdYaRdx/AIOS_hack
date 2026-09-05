from __future__ import annotations

import json
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]


def _load(name: str) -> dict[str, object]:
    return json.loads((ROOT / "experiments" / "chdd_parity" / name).read_text(encoding="utf-8"))


def test_model_y_workbook_audit_reconciles_physical_events_and_economics() -> None:
    audit = _load("workbook_audit_20260905.json")
    model_y = audit["model_y"]
    assert model_y["opm"]["chdd_m"] == pytest.approx(5326.453465501771)
    assert model_y["tnavigator"]["chdd_m"] == pytest.approx(5261.15880309625)
    comparison = model_y["opm_minus_tnavigator"]
    assert comparison["chdd_delta_m"] == pytest.approx(65.29466240552028)
    assert comparison["relative_delta_percent_of_tnavigator"] == pytest.approx(1.241069978102422)
    assert comparison["physical_cumulative_delta"]["oil"] == pytest.approx(1.195261247605231)
    assert comparison["event_delta"]["esp_replacements"] == -24
    assert comparison["economic_component_delta_m_rub"]["fcf"] == pytest.approx(87.65472090167987)
    assert set(comparison["annual_fcf_delta_m_rub"]) == {str(year) for year in range(2007, 2016)}


def test_model_z_rebase_is_independent_and_remains_open() -> None:
    audit = _load("workbook_audit_20260905.json")
    rebase = audit["model_z"]["rebase_2007"]
    assert rebase["independent_rebased_chdd_m"] == pytest.approx(11869.58637373553)
    assert rebase["local_strict_opm_baseline_chdd_m"] == pytest.approx(11773.948156824054)
    assert rebase["organizer_rebased_minus_local_m"] == pytest.approx(95.63821691147677)
    assert rebase["status"] == "open_unexplained"


def test_well49_audit_is_conservative_and_preserves_candidate_observations() -> None:
    audit = _load("well49_evidence_audit_20260905.json")
    assert audit["classification"] == "EVIDENCE_INCOMPLETE"
    assert audit["checkout_verification"]["independent_chain_verified"] is False
    assert audit["claim_gate"]["reported_plus_137_66_chdd_claim_allowed"] is False
    assessments = audit["candidate_assessments"]
    assert assessments["unique01_09_injector_49_down10"]["reported_classification"] == "PHYSICAL_OR_ECONOMIC_FLATNESS"
    assert assessments["unique01_10_injector_49_up10"]["reported_classification"] == "CONTROL_SEMANTIC_COLLAPSE"
    assert assessments["unique01_10_injector_49_up10"]["reported_materialization_audit"]["controls_changed"] == 0
    assert assessments["unique01_11_injector_49_up10_corrected"]["reported_classification"] == "PHYSICAL_OR_ECONOMIC_FLATNESS"

from __future__ import annotations

import json
from pathlib import Path

from aios_track2.api.server import _html, build_status_payload
from aios_track2.runtime.physical import load_current_physical_incumbent


ROOT = Path(__file__).resolve().parents[1]


def test_current_physical_incumbent_is_the_authoritative_ui_source() -> None:
    status = build_status_payload()
    current = status["physical_incumbent"]
    manifest = load_current_physical_incumbent(ROOT)

    assert current["incumbent_id"] == manifest["incumbent_id"]
    assert current["candidate_id"] == current["incumbent_id"]
    current_strict = current["provisional_strict_opm"]
    expected = manifest["expected_result"]
    assert current_strict["candidate_chdd_m"] == expected["official_chdd_m"]
    assert current_strict["baseline_chdd_m"] == expected["baseline_chdd_m"]
    assert current_strict["delta_chdd_m"] == expected["delta_chdd_m"]
    assert current_strict["uplift_percent"] == expected["uplift_percent"]
    assert current_strict["reproduction_count"] == manifest["independent_reproduction"]["reproduction_count"]
    assert current_strict["reproduction_absolute_diff"] == manifest["independent_reproduction"]["absolute_diff_m"]
    assert current["control_summary"]["well_id"] == "6"
    assert current["control_summary"]["candidate_rate"] == 195.0
    assert current["schedule"]["sha256"] == manifest["schedule"]["sha256"]
    assert current["fidelity"] == "provisional_strict_opm"
    assert current["organizer_reference"]["status"] == "NOT_CONFIRMED"


def test_evaluator_ui_separates_current_physical_and_predicted_run_entities() -> None:
    html = _html().decode("utf-8")

    for marker in (
        "BEST PHYSICAL RESULT",
        "CURRENT PHYSICAL INCUMBENT",
        "Текущий лучший физически подтвержденный кандидат",
        "optimization-physical-reference",
        "ПРОГНОЗНЫЙ РЕЗУЛЬТАТ",
        "Predicted baseline ЧДД",
        "Predicted winner ЧДД",
        "Predicted delta ЧДД",
        "Predicted uplift",
        "Прогнозный победитель не заменяет physical incumbent до отдельной физической проверки.",
        "Скачать wells_schedule.inc этого запуска",
        "Это schedule конкретного predicted run. Он не является current physical submission candidate.",
        "MAS trace доступна в технических деталях",
    ):
        assert marker in html

    assert "current().provisional_strict_opm" in html
    assert "s?.physical_incumbent?.provisional_strict_opm" in html
    final_script = html.rsplit("<script>", 1)[-1]
    assert "state.status?.h14_evidence?.provisional_strict_opm" not in final_script
    assert "11918.286708230084" not in html


def test_physical_page_keeps_exact_binding_and_historical_h14_isolation() -> None:
    html = _html().decode("utf-8")

    for marker in (
        "physical-technical-details",
        "Технические детали физической проверки",
        "physical-absolute-diff",
        "Schedule SHA-256",
        "Exact CHDD",
        "Reproductions",
        "Δ inflow",
        "Δ outflow",
        "Δ FCF",
        "Official CHDD delta",
        "Historical reference only",
        "Historical H14-001 не используется в current incumbent fields.",
    ):
        assert marker in html

    assert "const current=()=>state.status?.physical_incumbent||{}" in html
    assert "historical-h14-summary" in html
    assert "H14-001 · исторический H14-001 отдельно" not in html


def test_evaluator_ui_has_truthful_readiness_and_stable_steppers() -> None:
    html = _html().decode("utf-8")

    assert "Live MAS available · Polza" in html
    assert "Offline/typed MAS available · live provider not configured" in html
    assert "Strict OPM replay unavailable in current environment" in html
    assert "Saved physical evidence" in html
    assert "stepper-overview" in html
    assert "stepper-result" in html
    assert ".stepper-num,.pipeline-num" in html
    assert "align-items:center!important" in html
    assert "224 месяца · 224 месяца" not in html
    assert "(недоступен) (недоступен)" not in html

    payload = build_status_payload()
    assert payload["physical_incumbent"]["incumbent_id"] != payload["h14_evidence"]["incumbent_id"]
    assert payload["physical_incumbent"]["provisional_strict_opm"]["candidate_chdd_m"] != payload[
        "h14_evidence"
    ]["provisional_strict_opm"]["candidate_chdd_m"]
    assert "POLZA_API_KEY" not in json.dumps(payload)


def test_evaluator_ui_exposes_structured_multi_agent_trace_summary() -> None:
    html = _html().decode("utf-8")

    for marker in (
        "MAS planning evidence",
        "LIVE MAS · Polza",
        "OFFLINE / TYPED MAS",
        "LIVE FAILED · OFFLINE FALLBACK",
        "Planner proposals",
        "Conflicts / resolution",
        "Typed proposals → SearchPlan",
        "Raw MAS JSON · без скрытого chain-of-thought",
        "numerical optimizer remains authority",
        "OFFLINE_FALLBACK",
        "DETERMINISTIC_COVERAGE",
    ):
        assert marker in html

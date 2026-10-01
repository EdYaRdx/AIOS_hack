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
        "Скачать schedule прогнозного запуска",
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


def test_jury_overview_uses_official_results_and_balanced_classical_comparison() -> None:
    html = _html().decode("utf-8")

    for marker in (
        "jury-title",
        "Финалист хакатона — 3-е место в Track 2",
        "CANDIDATE_SAFE",
        "4 666,4",
        "4 678,4",
        "5 102,7",
        "5 141,3",
        "−436,3 млн ₽ · −8,55%",
        "−462,9 млн ₽ · −9,00%",
        "12,0 млн ₽ (0,26%)",
        "38,6 млн ₽ (0,76%)",
        "не утверждение о точности или универсальном превосходстве",
        "Численный оптимизатор выбирает управляющие воздействия",
        "01.01.2007 — 01.09.2025",
        "≤ 600 м³/сут",
        "0,85–1,15",
        "≥ 108 атм",
        "≥ 50 атм",
        "≤ 300 атм",
        "UNKNOWN · локальный отчёт не приложен",
        "legacy-overview-archive",
        "historical-research-archive",
    ):
        assert marker in html

    assert "1.29%" not in html
    assert "1,29%" not in html
    assert "PREDICTED / SURROGATE" in html
    assert "Это schedule конкретного predicted run. Он не является current physical submission candidate." in html


def test_final_download_is_fail_closed_and_run_taxonomy_does_not_promote_validation_ready() -> None:
    html = _html().decode("utf-8")
    final_script = html.rsplit("<script>", 1)[-1]
    run_taxonomy = final_script.split("const classifyRun = (card) =>", 1)[1].split("const applyRunFilter", 1)[0]
    status = build_status_payload()["final_submission"]

    assert 'id="jury-final-download"' in html
    assert "final.submission_ready === true" in final_script
    assert "final.submission_status === 'SUBMISSION_APPROVED'" in final_script
    assert "final.submission_schedule_available === true" in final_script
    assert "final.candidate_id === 'CANDIDATE_SAFE'" in final_script
    assert "fetch('/api/final-submission/schedule'" in final_script
    assert "x-aios-final-candidate" in final_script
    assert "x-aios-final-sha256" in final_script
    assert "removeAttribute('href')" in final_script
    assert "oldFinalLink.removeAttribute('href')" in final_script
    assert "/api/final-submission/schedule" in final_script
    assert "ORGANIZER_VALIDATED" in run_taxonomy
    assert "PHYSICAL_VERIFIED" in run_taxonomy
    assert "VALIDATION_READY" not in run_taxonomy
    assert "PREDICTED / SURROGATE" in run_taxonomy
    assert status["candidate_id"] != "CANDIDATE_SAFE"
    assert status["submission_ready"] is False


def test_jury_pages_have_responsive_filters_and_visible_focus_states() -> None:
    html = _html().decode("utf-8")

    for marker in (
        "data-run-filter=\"all\"",
        "data-run-filter=\"official\"",
        "data-run-filter=\"predicted\"",
        "data-run-filter=\"research\"",
        "data-run-filter=\"failed\"",
        "@media(max-width:1120px)",
        "@media(max-width:780px)",
        "@media(max-width:520px)",
        ".jury-button:focus-visible",
        "aria-pressed",
        "role=\"status\"",
        "EXPERT MODE",
    ):
        assert marker in html


def test_jury_handoff_and_simulator_results_are_explicit_and_fail_closed() -> None:
    html = _html().decode("utf-8")

    for marker in (
        "Файл handoff",
        "wells_schedule.inc",
        "Результат OPM Flow",
        "Результат tNavigator",
        "Показать, если подтверждён",
        "Результат подтверждён в двух симуляторах",
        "CHDD 4 666,4 млн ₽ · результат организаторской оценки",
        "CHDD 4 678,4 млн ₽ · результат организаторской оценки",
        "это не мера точности",
        "сопоставимой пары финальных AIOS и классической сеток",
        "не приписываются различия отдельным решениям",
        "без соответствующих отчётов",
    ):
        assert marker in html

    assert "id=\"jury-final-hash\"" in html
    assert "submission_ready === true" in html
    assert "oldFinalLink.removeAttribute('href')" in html
    assert "1.29%" not in html
    assert "1,29%" not in html


def test_jury_navigation_modes_and_run_sorting_remain_presentation_only() -> None:
    html = _html().decode("utf-8")
    final_script = html.rsplit("<script>", 1)[-1]

    for marker in (
        'data-scroll-target="comparison-title"',
        "target.scrollIntoView(",
        "MAS ON: live LLM-агенты через Polza при настроенном API; иначе offline/typed MAS.",
        "MAS OFF · deterministic typed plan",
        "agent-assisted typed SearchPlan",
        "current physical incumbent без отдельного Strict OPM replay",
        "sortRunCards",
        "const categoryOrder = {official: 0, predicted: 1, research: 2, failed: 3}",
        "Date.parse(row.cells?.[1]?.textContent || '')",
        "aria-pressed",
        "Расширенные настройки · seed, бюджет, ширина поиска и LLM metadata",
        "Среда и готовность компонентов",
    ):
        assert marker in final_script

    assert "#comparison-title" not in final_script

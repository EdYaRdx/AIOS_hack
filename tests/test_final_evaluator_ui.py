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


def test_evaluator_ui_separates_historical_local_evidence_from_predicted_run() -> None:
    html = _html().decode("utf-8")

    for marker in (
        "optimization-physical-reference",
        "Новый screening run",
        "▷  Запустить screening run",
        "Историческая physical reference · PRE-FINAL / RESEARCH · не финальная заявка",
        "Историческая локальная проверка",
        "Это локальное исследовательское evidence, не результат организаторов и не финальная заявка.",
        "ПРОГНОЗНЫЙ РЕЗУЛЬТАТ",
        "Predicted baseline ЧДД",
        "Predicted winner ЧДД",
        "Predicted delta ЧДД",
        "Predicted uplift",
        "Обычный запуск выполняет MAS и численную оптимизацию на surrogate и формирует прогноз.",
        "не заменяет результат отдельной физической проверки",
        "Скачать wells_schedule.inc этого запуска",
        "Это schedule конкретного predicted run. Он не является текущей физической заявкой и не содержит organizer replay.",
        "MAS trace доступна в технических деталях",
    ):
        assert marker in html

    final_script = html.rsplit("<script>", 1)[-1]
    assert "card=document.createElement('details');card.id='optimization-physical-reference'" in html
    assert "details.open" not in final_script
    assert "card.innerHTML=`<div class=\"section-title\"" in html
    assert "note.id='result-separation-note'" not in html
    assert "current().provisional_strict_opm" in html
    assert "s?.physical_incumbent?.provisional_strict_opm" in html
    assert "state.status?.h14_evidence?.provisional_strict_opm" not in final_script
    assert "11918.286708230084" not in html


def test_physical_page_keeps_exact_binding_and_historical_h14_isolation() -> None:
    html = _html().decode("utf-8")

    for marker in (
        "physical-technical-details",
        "Технические детали физической проверки",
        "physical-absolute-diff",
        "Schedule SHA-256",
        "Локальное physical evidence",
        "Не organizer-native результат и не финальная заявка.",
        "Повторы Strict OPM",
        "Δ inflow",
        "Δ outflow",
        "Δ FCF",
        "Official CHDD delta",
        "Historical reference only",
        "H14-001 сохранён только как исторический reference.",
    ):
        assert marker in html

    assert "const current=()=>state.status?.physical_incumbent||{}" in html
    assert "historical-h14-summary" in html
    assert "PRE-FINAL · RESEARCH" in html
    assert "currentLabel=id?`${id} · ${controlLabel()}`" in html
    assert "H14-001 · исторический H14-001 отдельно" not in html


def test_evaluator_ui_has_truthful_readiness_and_stable_steppers() -> None:
    html = _html().decode("utf-8")

    assert "OPTIONAL · используется offline/typed MAS; live provider не настроен" in html
    assert "Повторный replay недоступен здесь" in html
    assert "Повторный Strict OPM replay" in html
    assert "Недоступен в текущем окружении" in html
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
        "AIOS Track 2 / Model Z",
        "Результат Track 2",
        "CANDIDATE_SAFE",
        "4 666,4",
        "4 678,4",
        "5 102,7",
        "5 141,3",
        "−436,3 млн ₽ · −8,55%",
        "−462,9 млн ₽ · −9,00%",
        "классическое решение имеет больший CHDD в обеих моделях.",
        "не доказывает точность или общее превосходство",
        "численный optimizer выбирает rates",
        "01.01.2007 — 01.09.2025",
        "≤ 600 м³/сут",
        "0,85–1,15",
        "≥ 108 атм",
        "≥ 50 атм",
        "≤ 300 атм",
        "Локальная per-metric проверка не загружена",
        "legacy-overview-archive",
        "historical-research-archive",
        "Методика сравнения и ограничения вывода",
        "классическое решение имеет больший CHDD в обеих моделях.",
    ):
        assert marker in html

    assert "1.29%" not in html
    assert "1,29%" not in html
    assert "PREDICTED / SURROGATE" in html
    assert "Это schedule конкретного predicted run. Он не является текущей физической заявкой и не содержит organizer replay." in html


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


def test_local_final_physical_evidence_surfaces_bhp_unit_hold() -> None:
    html = _html().decode("utf-8")

    assert "producer BHP: HOLD" in html
    assert "50,0 bara при требовании 50 атм = 50,6625 bara" in html
    assert "прежняя проверка сравнила 50,0 с 50,0 без конверсии" in html
    assert "BHP gate не PASS до unit-aware пересчёта" in html
    assert "BHP добывающих ≥50; BHP нагнетательных ≤300" not in html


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


def test_expert_mode_empty_state_has_context_and_history_call_to_action() -> None:
    html = _html().decode("utf-8")

    for marker in (
        "Выберите завершённый запуск",
        "После выбора отчёта здесь доступны:",
        "MAS trace и typed planner intents",
        "ранжирование кандидатов",
        "диагностика численного optimizer",
        "Official CHDD decomposition",
        "provenance и raw JSON",
        'data-action=\"go-runs\">Перейти к истории запусков',
    ):
        assert marker in html


def test_jury_handoff_and_simulator_results_are_explicit_and_fail_closed() -> None:
    html = _html().decode("utf-8")

    for marker in (
        "Файл управляющей последовательности",
        "wells_schedule.inc",
        "Результат OPM Flow",
        "Результат tNavigator",
        "Локальная pre-submission проверка · не результат организаторов",
        "Переданные результаты оценки двух симуляторов",
        "CHDD 4 666,4 млн ₽",
        "CHDD 4 678,4 млн ₽",
        "это не мера точности и не универсальное свойство",
        "сопоставимой пары финальных сеток",
        "не organizer-native оценка и не файл для сдачи из текущего репозитория",
        "7ec93189cdb22c2d4b3731492a4af9c4da60e6a82295bec07a448fc1108a8b9e",
        "Файл не встроен в текущую UI-сборку",
        "Per-metric локальные результаты указаны отдельно в раскрываемой pre-submission записи.",
        "По validation brief",
        "первичный result receipt не встроен в UI-сборку",
        "producer BHP: HOLD",
        "50,0 bara при требовании 50 атм = 50,6625 bara",
    ):
        assert marker in html

    assert "ОРГАНИЗАТОРСКИЙ РЕЗУЛЬТАТ" not in html
    assert "Команда ROMASHKA_misis_guap_udgu_izhgtu заняла 3-е место" not in html

    assert 'id="jury-final-download"' in html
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
        "не выполняет Strict OPM replay и не заменяет результат отдельной физической проверки",
        "sortRunCards",
        "const categoryOrder = {official: 0, predicted: 1, research: 2, failed: 3}",
        "Date.parse(row.cells?.[1]?.textContent || '')",
        "aria-pressed",
        "Расширенные настройки · seed, бюджет, ширина поиска и LLM metadata",
        "Среда и готовность компонентов",
    ):
        assert marker in final_script

    assert "#comparison-title" not in final_script

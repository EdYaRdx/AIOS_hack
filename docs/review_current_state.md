# Ревью текущего состояния

Дата: 2026-09-01.

## Итог

AIOS Track 2 — воспроизводимый constrained optimization runtime с bounded
MAS control plane, заменяемым trajectory provider и official CHDD authority.
Текущий `team_surrogate` подключён как predicted/provisional provider. Он не
является high-fidelity Model Z simulator.

## Готово

| Область | Статус | Evidence |
|---|---|---|
| Core и optimizer | READY | `100 passed`, deterministic scenarios |
| CHDD | READY | `OfficialChddAdapter` и organizer implementation |
| Scenario/RunResult | READY | JSON scenario, report, manifest, top candidates |
| MAS boundary | READY | typed planners, coordinator, compiler |
| Team surrogate | READY | artifact validation, inference, conformance tests |
| Provisional E2E | READY | MAS-OFF candidate -> CHDD -> schedule -> parse-back |
| API/UI | READY FOR OFFLINE | status, catalog, run, history, download |
| Live MAS repeat | BLOCKED | текущий Polza HTTPS transport error |
| Docker | BLOCKED | daemon не запущен |

## Economic authority

Baseline и optimized проходят через один `CandidateEvaluator` и один
`OfficialChddAdapter`. Predicted trajectory не становится Model Z truth и не
считает NPV самостоятельно.

## Quality signal

Предыдущий controlled A/B показал uplift на MAS OFF development providers и
`baseline == optimized` на MAS ON. Причина — planner/SearchPlan мог выбрать
неисполняемый региональный event при пустых factors. Это tuning backlog и не
меняет provider, constraints, optimizer authority или CHDD.

## Главные риски

1. Нет verified unchanged Model Z simulator path.
2. Нет однозначно labelled train/development metrics для supplied artifact.
3. Current MAS ON live recheck зависит от внешнего Polza transport.
4. Docker runtime не проверен на текущей машине.

## Документационная граница

Текущие claims находятся в `README.md` и `docs/KT2_*.md`. Материалы
`docs/internal/**` — архив research/review/prompts и могут описывать более
раннее состояние. Organizer originals не редактируются.

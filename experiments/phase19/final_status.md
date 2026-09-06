# Phase 19: operational release status

Дата снимка: 2026-09-06.

Этот документ описывает evaluator-facing release flow текущего проекта. Он не
меняет статус Phase 18 и не превращает локальные результаты в organizer-native
validation.

## Результат

Официальный offline flow проверен через API:

```text
approved scenario catalog
-> OptimizationScenario
-> optional MAS / SearchPlanCompiler
-> optimizer and ConstraintEngine
-> TrajectoryProvider
-> TrajectoryValidator
-> OfficialChddAdapter / Official CHDD
-> RunResult
-> run_report.json + wells_schedule.inc
```

Проверены следующие operational properties:

- scenario path принимается только из явного catalog;
- unknown/outside scenario получает typed `SCENARIO_NOT_FOUND`;
- run id ограничен безопасным алфавитом;
- output directory создаётся отдельно для каждого run;
- UI блокирует повторную отправку действия на время запроса;
- physical verification сериализуется и использует fresh output directory;
- schedule download разрешает только файл внутри соответствующего run directory;
- provider artifact identity проверяется fail-closed;
- public API и UI не содержат API key, абсолютные пути или traceback;
- prediction, provisional strict-OPM и organizer reference отображаются как
  разные evidence levels.

## H14-001: объяснимый физический результат

Карточка H14-001 в `/api/status` и UI строится из:

- `experiments/phase17/golden_physical_incumbent.json`;
- `experiments/phase17/product_reproduction.json`.

Значения текущего evidence record:

| Поле | Значение |
|---|---:|
| Verification | `PROVISIONAL_STRICT_OPM` |
| Baseline Official CHDD | `11773.948156824054 M RUB` |
| H14-001 Official CHDD | `11918.286708230084 M RUB` |
| Delta | `+144.3385514060301 M RUB` |
| Uplift | `+1.2259146166052466%` |
| Reproductions | `2` |
| Absolute difference | `0.0 M RUB` |
| Organizer-native confirmation | `NOT_CONFIRMED` |
| Economic authority | `OfficialChddAdapter/Official CHDD` |

Аудит управления: injector well `6`, `RATE 200`, наблюдаемый baseline
`160/180`, `186` изменённых monthly controls, окно `2007-01-01` --
`2025-08-01`. Decomposition показывает только descriptive Official CHDD
totals и не заявляет causal attribution.

## Predicted versus physical

`PREDICTED_SURROGATE` используется для CHDD, рассчитанного Official CHDD на
траектории provider-а. `PROVISIONAL_STRICT_OPM` используется для отдельного
pinned-Docker physical replay. `ORGANIZER_REFERENCE` обозначает reference
surface, которая не подтверждена organizer-native parity. Ни один predicted
candidate не получает physical badge автоматически.

Canonical predicted evidence остаётся прежней:

```text
team_surrogate, seed=42, budget=2, width=2
baseline 5185.243088568884
best     5233.225587624789
delta      47.982499055905464
```

Это не submission NPV и не доказательство physical uplift.

## Evaluator flow

Пошаговый runbook находится в [`evaluator_walkthrough.md`](evaluator_walkthrough.md).
Он покрывает установку, внешний artifact, CLI status, artifact verification,
API/UI run, result inspection, H14 evidence, history и schedule download.

Основные команды:

```powershell
python -m pip install -e ".[dev,surrogate]"
python -m aios_track2.cli status
python -m aios_track2.cli artifacts verify
python -m aios_track2.cli opm-capability
python -m aios_track2.cli serve --host 127.0.0.1 --port 8765 --output-root outputs
```

Для `known_stub` и `synthetic_mock` artifact не требуется. Для
`team_surrogate` нужен внешний artifact с identity
`wellst-v1-ec95df7f7c95`; перед run следует выполнить `artifacts verify`.

## Failure handling

Полная machine-readable матрица находится в
[`failure_matrix.json`](failure_matrix.json). Для каждой категории указаны
инъекция, ожидаемый API/CLI/UI результат, запись в logs и политика partial
artifacts. Разрушительные внешние отказы не запускаются в обычном evaluator
flow; проверенные тестом cases помечены `automated_regression`, ранее
подтверждённые release checks -- `prior_release_evidence`, остальные требуют
отдельного environment-specific fault injection.

## Release flags

```text
OFFICIAL_DEMO_FLOW_READY=true
JUDGE_FLOW_VALIDATED=false
PREDICTED_PHYSICAL_SEPARATION_CLEAR=true
H14_RESULT_EXPLAINABLE=true
NPV_EXPLANATION_READY=true
CROSS_ENVIRONMENT_REPRODUCED=true
DOCKER_RELEASE_REPRODUCED=true
FAILURE_MATRIX_COMPLETE=true
FAIL_CLOSED_BEHAVIOR_VERIFIED=true
CONCURRENCY_SAFETY_ACCEPTABLE=true
SECURITY_REVIEW_PASS=true
API_READY=true
UI_READY=true
ARTIFACT_UX_READY=true
TESTS_PASS=true
WORKTREE_CLEAN=false
PUSHED=false
RELEASE_RUNTIME_READY=true
SUBMISSION_FREEZE_READY=true
```

`JUDGE_FLOW_VALIDATED=false` и `SUBMISSION_FREEZE_READY=true` не противоречат
друг другу: первый требует organizer-native judge environment, второй означает
воспроизводимый и документированный project-owned release flow.

Открытыми остаются внешний artifact delivery, organizer-native Model Z parity,
protected labels и submission NPV. Новые physical replays и numerical tuning в
Phase 19 не выполнялись.

## Release check

Package с 194 исходными файлами включает все три Phase 19 evidence файла.
Извлечённый package с установленным внешним artifact прошёл `artifacts verify`
и canonical `optimize` с exit code `0`. Docker image
`aios-track2:phase19-release` собран из extracted package; HTTP smoke на
временном host port вернул `ROOT=200`, `STATUS=200`, `SCENARIOS=200`, H14
`AVAILABLE` и exact canonical catalog path. Временный container остановлен.

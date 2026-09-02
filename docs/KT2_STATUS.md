# Статус KT2

Дата проверки: 2026-09-02.

## Краткий вердикт

Product core Phase 6 hardening и Phase 7 integration pass завершены. Runtime
принимает canonical `OptimizationScenario`, выполняет constrained sparse search,
проверяет trajectory и post-trajectory constraints, считает baseline и
candidates через `OfficialChddAdapter`, а затем сохраняет `RunResult`, schedule
и provenance.

Текущий `team_surrogate` технически интегрирован как provisional WellST
provider. Это не unchanged high-fidelity Model Z simulator: real dynamic initial
state, organizer baseline parity и final submission evidence ещё не подтверждены.

## Матрица готовности

| Контур | Статус | Фактическое подтверждение |
|---|---|---|
| Source/runtime boundary | READY | Единственный editable Python source - `src/aios_track2`; `build/` не входит в package |
| Scenario / RunResult | READY | JSON scenario, stable report, manifest, top candidates и diagnostics |
| SearchPlan / MAS boundary | READY | Typed intents, deterministic compiler, bounded review/replan |
| Constraint knowledge | READY | `known` / `unknown` / `not_applicable`, audited repairs |
| Post-trajectory gate | READY | Известная violation отклоняется до CHDD |
| START contract | READY | START возможен только после известного active control |
| Official CHDD | READY | Baseline и candidates используют один `OfficialChddAdapter` |
| Current provisional surrogate | READY FOR INTEGRATION | Artifact `wellst-v1-ec95df7f7c95`, manifest/schema/hash checks и inference |
| Full-horizon product path | READY | 103 wells, 224 monthly steps, 23 072 trajectory points |
| API/UI | READY FOR OFFLINE | Inspector, run, history, traces, diagnostics и schedule download |
| Docker runtime | VERIFIED | Build и container с read-only artifact mount проверены |
| High-fidelity Model Z | BLOCKED | Unchanged OPM Flow/PINCHREG path не verified |
| Organizer baseline parity | BLOCKED | Reference NPV и полный validation profile не подтверждены |
| Final submission | BLOCKED | Provisional artifact и внешние verification blockers |

## Acceptance evidence

| Проверка | Результат |
|---|---|
| Regression suite | `111 passed in 12.37s` |
| Direct provider inference | `412/412` points, finite output, validator pass |
| Full horizon, `synthetic_mock` | `PASSED`, 103 × 224, `23 072/23 072` parse-back |
| Full horizon, current `team_surrogate` | `PASSED`, 103 × 224, `23 072/23 072` parse-back |
| MAS OFF, current surrogate | `PASSED`, baseline `8.642815`, optimized `9.246284`, delta `+0.603469` |
| MAS ON, current surrogate | `PASSED` after one transient planner schema retry; trace and provenance сохранены |
| API/UI | Offline run, inspector, history, trace and schedule download passed |
| Docker | Image/runtime passed with artifact mounted read-only |
| Package and security checks | Allowlist, manifest/checksums, secret scan and `.env` protection passed |

Значения NPV выше являются integration evidence для provisional/development
providers. Они не являются organizer-verified Model Z economics.

## Current artifact

```text
artifact_id          = wellst-v1-ec95df7f7c95
architecture         = WellST-v1
dataset_version      = model-z-opm-reconciled-plus-pilot-20260902-unique01-04
fidelity              = provisional_pretrain
feature_schema       = model-z-runtime-features-with-physical-v1
checkpoint_sha256     = ec95df7f7c9564f1b72623d45f2f15f58a8200428140355e7e1d168dcc05d444
```

Артефакт локально находится в ignored path
`artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/`.
Weights не добавляются в Git. Предыдущий artifact сохранён отдельно для
rollback; подробности находятся в [статусе surrogate](KT2_SURROGATE_STATUS.md).

## Readiness flags

Ниже - acceptance snapshot Phase 7. Команда `aios-track2 status` дополнительно
показывает текущую доступность локальных файлов, сети и optional dependencies;
она не превращает прошлый acceptance run в постоянное runtime-состояние.

```text
ARCHITECTURE_PRESERVED = true
OPTIMIZER_CORE_FROZEN = true
CHDD_AUTHORITY_PRESERVED = true
CONSTRAINT_KNOWLEDGE_EXPLICIT = true
POST_TRAJECTORY_CONSTRAINT_GATE_READY = true
FAKE_LIMITS_REMOVED = true
START_ACTION_CONSISTENT = true
READINESS_CANONICAL = true
FULL_HORIZON_PRODUCT_RUNTIME_READY = true
PERFORMANCE_INSTRUMENTATION_READY = true
DETERMINISTIC_PACKAGING_READY = true
PACKAGE_SECRET_SAFE = true
DOCKERFILE_READY = true
DOCKER_BUILD_VERIFIED = true
DOCKER_RUNTIME_VERIFIED = true
DECISION_EXPLANATION_READY = true
SCENARIO_INSPECTOR_READY = true
MAS_BOUNDED_REPLAN_READY = true
EXPERIMENT_RUNNER_READY = true
INITIAL_STATE_CONTRACT_READY = true
REAL_INITIAL_STATE_AVAILABLE = true (campaign lane; provisional strict-OPM source)
CURRENT_PROVISIONAL_SURROGATE = wellst-v1-ec95df7f7c95
ORGANIZER_BASELINE_PARITY_VERIFIED = false
HIGH_FIDELITY_MODEL_Z_VERIFIED = false
PRODUCT_CORE_FROZEN = true
SUBMISSION_READY = false
```

## Что осталось до submission

1. Получить real dynamic initial-state evidence.
2. Воспроизвести unchanged Model Z replay и parity criteria.
3. Получить split-labelled development/test evidence без открытия blind set.
4. Подтвердить organizer validation profile и финальную submission procedure.

MARL, новая reservoir physics, новый optimizer и крупный tuning остаются вне
этого integration pass. Organizer originals и официальный CHDD в Phase 7 не
изменялись.
## Phase 8 campaign preparation

Реальный/provisional initial state подключён только в отдельный
`experiments/campaign/configs/baseline_real_initial_state_v1.json`; demo
сценарии и их acceptance semantics не изменены. Один baseline на 103 wells ×
224 months прошёл trajectory validation и supported-subset parse-back:
`5185.243089 -> 5233.225588`, delta `+47.982499`, runtime `15062.82 ms`.

Campaign ledger/state/incumbent/Top-K/replay infrastructure готова. Strict OPM
project boundary подготовлена, но runner не настроен; поэтому strict baseline
не объявлен. `NOT_VALIDATION_READY`, `HIGH_FIDELITY_MODEL_Z_VERIFIED=false` и
`SUBMISSION_READY=false` остаются фактическими.

## Phase 8.6 update

Strict OPM replay boundary теперь исполняем локально через pinned upstream
pipeline и image digest `sha256:18c497f6a918c160cd290081d4163abf6e2c349797e18e3b5669c9095044adff`.
Полный baseline успешно пересчитан через OPM Flow и `OfficialChddAdapter`:
103 wells, 224 monthly intervals, CHDD `11773.948156824054`. Provenance и
hashes сохранены в `experiments/campaign/replays/baseline_local_strict_opm.json`.

Это остаётся `provisional_strict_opm`: exact local `n0015` schedule не найден,
поэтому `STRICT_OPM_KNOWN_CASE_PARITY=false`,
`STRICT_OPM_INCUMBENT_READY=false`, `HIGH_FIDELITY_MODEL_Z_VERIFIED=false` и
`SUBMISSION_READY=false`.
## Phase 8.7 update

Локальный strict-OPM baseline зарегистрирован как `STRICT_OPM_INCUMBENT_V0` с
Official CHDD `11773.948156824054`. Текущий surrogate incumbent повторно
прогнан через тот же lane как `SURROGATE_INCUMBENT_OPM_PHASE87`: CHDD
`11773.948156824054`, delta `0.0`, verdict `REJECT` из-за равенства incumbent.

Это закрывает локальный candidate -> OPM -> Official CHDD -> keep/reject loop.
Known-case `n0015` остаётся optional reproducibility evidence, а не campaign
blocker; exact local schedule отсутствует. Fidelity остаётся
`provisional_strict_opm`, `max_injection_rate` остаётся `UNKNOWN`.

```text
STRICT_OPM_EXECUTABLE = true
STRICT_OPM_BASELINE_READY = true
STRICT_OPM_INCUMBENT_READY = true
SURROGATE_INCUMBENT_LOCAL_OPM_REPLAYED = true
SURROGATE_TO_OPM_PROMOTION_LOOP_VERIFIED = true
STRICT_OPM_KNOWN_CASE_PARITY = false
KNOWN_CASE_PARITY_REQUIRED_FOR_CAMPAIGN = false
LONG_RUN_CAMPAIGN_READY = true
HIGH_FIDELITY_MODEL_Z_VERIFIED = false
ORGANIZER_PARITY_VERIFIED = false
SUBMISSION_READY = false
```

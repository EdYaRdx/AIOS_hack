# Финальный статус Phase 7

Дата проверки: 2026-09-02.

## Итог

`PRODUCT_CORE_FROZEN = true`. Основные runtime boundaries сохранены: MAS выдаёт
typed scope, `SearchPlanCompiler` компилирует его в `SearchPlan`, optimizer
создаёт candidates, provider выдаёт только trajectory, а `OfficialChddAdapter`
остаётся экономическим authority.

`SUBMISSION_READY = false`: отсутствуют verified high-fidelity Model Z path,
organizer baseline parity и реальные dynamic initial observations. Новый
`wellst-v1-ec95df7f7c95` промотирован как `current provisional`, но
остаётся `provisional_pretrain`, поэтому его NPV нельзя называть submission
result.

## Acceptance evidence

| Проверка | Результат |
|---|---|
| Regression suite | `111 passed in 12.37s` |
| Full horizon `synthetic_mock` | `PASSED`, 103 wells, 224 steps, 23 072 points |
| Full horizon `team_surrogate` | `PASSED`, new artifact, `23 072/23 072` parse-back |
| Deterministic package | `96` source files, manifest и checksums |
| Secret scan | pass; `.env` ignored, package без key/token/weights |
| API/UI inspector | pass; HTML/API не раскрывают secret |
| Docker | `PASSED`, image/runtime с read-only artifact mount |

Full-horizon values:

```text
synthetic_mock: baseline=5477.327798170112 optimized=5497.298760893199 delta=19.970962723086814
team_surrogate old: baseline=1740.2149044941857 optimized=1763.3912409521165 delta=23.1763364579308
team_surrogate new: baseline=-231.13025873626285 optimized=-216.44011914521354 delta=14.690139591049302
```

Оба значения получены через provisional/development provider и официальный
project adapter CHDD; это не verified Model Z economics.

## Initial state

Контракт `aios.track2.initial-state.v1` готов и содержит date, source, fidelity,
feature schema, units, ordering hash, state hash и
`dynamic_values_available`. Текущая demo state явно помечена как
`schedule_modes` / `demo_default`; реального dynamic state нет.

## Readiness flags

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
REAL_INITIAL_STATE_AVAILABLE = false
FINAL_SURROGATE_AVAILABLE = false
ORGANIZER_BASELINE_PARITY_VERIFIED = false
HIGH_FIDELITY_MODEL_Z_VERIFIED = false
PRODUCT_CORE_FROZEN = true
PRODUCT_SIDE_WORK_REMAINING = true
CURRENT_PROVISIONAL_SURROGATE = wellst-v1-ec95df7f7c95
WAIT_FOR_NEXT_SURROGATE = false
SUBMISSION_READY = false
```

## Phase 7 acceptance

New artifact: `wellst-v1-ec95df7f7c95`, `WellST-v1`, dataset
`model-z-opm-reconciled-plus-pilot-20260902-unique01-04`, feature schema
`model-z-runtime-features-with-physical-v1`, checkpoint SHA-256
`ec95df7f7c9564f1b72623d45f2f15f58a8200428140355e7e1d168dcc05d444`.
Direct inference passed `412/412`; full horizon passed `23,072/23,072` with
Official CHDD and parse-back. MAS OFF, MAS ON retry, API/UI, experiment runner
and Docker smoke passed. First MAS ON attempt had one transient Injection Planner
structured-output failure; no numerical or architectural workaround was added.

The artifact is technically compatible and is the current provisional default.
The previous artifact remains available for rollback. New recorded target MAE is
lower than the previous artifact for all eight targets, but metrics are not
split-labelled and the run still uses demo initial state.

`aios-track2 status` reports current local availability and does not persist a
previous acceptance run as runtime state. Therefore a fresh process can report
live or E2E flags as not currently verified even when the Phase 7 acceptance
evidence above is present.

## Phase 7 flags

```text
NEW_ARTIFACT_FOUND = true
NEW_ARTIFACT_VALID = true
NEW_ARTIFACT_HASH_VALID = true
NEW_ARTIFACT_SCHEMA_COMPATIBLE = true
INITIAL_STATE_CONTRACT_READY = true
REAL_INITIAL_STATE_AVAILABLE = false
NEW_ARTIFACT_DIRECT_INFERENCE_READY = true
NEW_ARTIFACT_FULL_HORIZON_READY = true
NEW_ARTIFACT_POST_CONSTRAINT_READY = true
NEW_ARTIFACT_CHDD_E2E_READY = true
NEW_ARTIFACT_MAS_OFF_READY = true
NEW_ARTIFACT_MAS_ON_READY = true
NEW_ARTIFACT_DOCKER_READY = true
NEW_ARTIFACT_UI_READY = true
NEW_ARTIFACT_EXPERIMENT_RUNNER_READY = true
BATCH_INFERENCE_NEEDED = false
NEW_ARTIFACT_BETTER_MODEL_EVIDENCE = true
NEW_ARTIFACT_PROMOTED_TO_CURRENT_PROVISIONAL = true
ORGANIZER_BASELINE_PARITY_VERIFIED = false
HIGH_FIDELITY_MODEL_Z_VERIFIED = false
PRODUCT_CORE_STILL_FROZEN = true
SUBMISSION_READY = false
```

## Deferred and external work

Следующим нужны real dynamic initial-state data, unchanged Model Z replay/parity,
split-labelled development/test evidence и high-fidelity validation. MARL,
новая physics, новый optimizer, full experiment matrix и high-fidelity replay
остаются deferred. Organizer originals и официальный CHDD в Phase 7 не изменялись.
## Phase 8 - Campaign preparation

`REAL_INITIAL_STATE_AVAILABLE = true`: validated companion initial state is
stored under `experiments/campaign/initial_state/` with 103 wells, date
`2007-01-01`, CSV SHA-256 `7416bdfeddd37631bfc18be8cfa6f510d3b694007622f856a8f7e02aa6126e61`
and state hash `3e6670d81cc99b36951f9e9244dd2f09d79badac9f3c77bed5b110c2157173ba`.
Its provenance is `provisional_strict_opm`, not organizer-authoritative and not
`verified_high_fidelity`.

The separate canonical `BASELINE_REAL_INITIAL_STATE_V1` used MAS OFF,
`team_surrogate`, seed 42, profile `normal` and budget 2. It produced baseline
`5185.243089`, best `5233.225588`, delta `+47.982499` (`+0.925366%`) in
`15062.82 ms`; trajectory validation and supported-subset schedule parse-back
passed for `23072/23072` points/controls. The result remains provisional and
`NOT_VALIDATION_READY` because `max_injection_rate` is unknown.

Campaign persistence is ready: `ledger.jsonl`, atomic `state.json`, separated
`incumbents.json`, Top-K promotion records and OPM replay records. The imported
`n0015` strict-OPM result is explicitly labeled `imported_upstream_evidence`;
it is not a local replay. `aios-track2 replay-opm` is a stable fail-closed
boundary, but no local runner is configured, so no strict baseline was claimed.
The blind split was untouched and no long campaign/search/tuning was run. A
small optional MAS ON acceptance stopped at the `production_planner` structured
output validation boundary after repair; the numerical campaign baseline remains
MAS OFF.

```text
REAL_INITIAL_STATE_AVAILABLE = true
REAL_INITIAL_STATE_INTEGRATED = true
FULL_HORIZON_REAL_INITIAL_STATE_READY = true
CANONICAL_CAMPAIGN_BASELINE_READY = true
STRICT_OPM_REPLAY_LANE_READY = true
STRICT_OPM_BASELINE_READY = false
CAMPAIGN_LEDGER_READY = true
CAMPAIGN_STATE_READY = true
INCUMBENT_REGISTRY_READY = true
TOP_K_PROMOTION_READY = true
OPM_REPLAY_RECORD_READY = true
CAMPAIGN_RESUME_READY = true
PROTECTED_BLIND_GUARDED = true
LONG_RUN_CAMPAIGN_READY = false
PRODUCT_CORE_PRESERVED = true
```

Details and exact resume commands: [autonomous_npv_campaign.md](autonomous_npv_campaign.md).

## Phase 8.6 - Strict OPM replay integration

`aios-track2 replay-opm` по умолчанию использует pinned upstream pipeline из
commit `1221e3cdfc40e02d3d8e601e22ce8a9ecb5e4eab`. Он создаёт fresh
compatibility working copy, запускает OPM Flow в digest-pinned image, экспортирует
provisional trajectory и считает экономику через `OfficialChddAdapter`. Legacy
external runner сохранён только при явном `--pipeline external`.

Первый полный local baseline выполнен успешно: 103 wells, 224 scored months,
Official CHDD `11773.948156824054`, Flow `832.503 s`, wrapper `863.395 s`.
Запись находится в `experiments/campaign/replays/baseline_local_strict_opm.json`.
Source/deck/replay/trajectory hashes и image digest сохранены в record; исходные
organizer files остались неизменными.

Exact `n0015` product schedule в текущем checkout не найден. Поэтому imported
upstream value `1646.526837` не считается локальной parity-проверкой и не
включает final readiness.

```text
STRICT_OPM_EXECUTABLE = true
STRICT_OPM_KNOWN_CASE_PARITY = false
STRICT_OPM_BASELINE_READY = true
STRICT_OPM_INCUMBENT_READY = false
LONG_RUN_CAMPAIGN_READY = false
HIGH_FIDELITY_MODEL_Z_VERIFIED = false
SUBMISSION_READY = false
```

Подробный контракт и команда запуска: [strict_opm_replay.md](strict_opm_replay.md).
## Phase 8.7 - Autonomous campaign gates unlocked

The local strict-OPM baseline is now registered as `STRICT_OPM_INCUMBENT_V0`.
Its Official CHDD is `11773.948156824054` and replay schedule SHA256 is
`013A37DEB58409E7D1EEF09DEE90E16FF2242702D212DE40148A9FBB7A34AAC7`.

The exact current surrogate incumbent `BASELINE_REAL_INITIAL_STATE_V1` was
replayed as `SURROGATE_INCUMBENT_OPM_PHASE87`: predicted surrogate delta
`+47.982499`, local strict-OPM delta `0.0`, uplift `0.0%`, runtime `864.423 s`.
The candidate was `REJECT`ed as equal to the incumbent. This exercises the
surrogate-to-OPM promotion/rejection loop without changing any numerical core.

Historical `n0015` parity remains optional reproducibility evidence and is not a
campaign blocker. Exact local schedule is unavailable. Fidelity remains
`provisional_strict_opm`; `max_injection_rate` remains `UNKNOWN`.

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

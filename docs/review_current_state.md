# Текущая рецензия AIOS Track 2

Дата: 2026-08-30. Это канонический pre-surrogate status snapshot, а не
предложение следующей фазы разработки. Значения основаны на текущем коде,
тестах и verified Phase 4C acceptance evidence.

## Итог

Проект представляет собой воспроизводимый constrained optimization runtime с
live LLM/MAS control plane и frozen trajectory-provider boundary. Numerical
economics остаётся за official CHDD; synthetic/mock и predicted trajectories
не доказывают Model Z physics.

## Readiness matrix

| Область | Статус |
|---|---|
| CORE / `CORE_INTEGRATION_READY` | READY / `true` |
| Numerical runtime / `NUMERICAL_RUNTIME_HARDENED` | READY / `true` |
| OPTIMIZER / `SPARSE_HIERARCHICAL_OPTIMIZER_READY` | READY / `true` |
| CHDD / official economic authority | READY / `true` |
| LIVE LLM / `LIVE_LLM_PROVIDER_READY` | READY / `true` |
| MAS runtime / `REAL_LLM_MAS_READY` | READY / `true` |
| API / `EXPERIMENT_API_READY` | READY / `true` |
| UI / `EXPERIMENT_UI_READY` | READY / `true` |
| TEAM SURROGATE SLOT / `TEAM_SURROGATE_SLOT_READY` | READY / `true` |
| REAL SURROGATE / `REAL_SURROGATE_READY` | NOT READY / `false` |
| HIGH-FIDELITY MODEL Z / `HIGH_FIDELITY_MODEL_Z_VERIFIED` | NOT VERIFIED / `false` |
| SUBMISSION / `SUBMISSION_READY` | NOT READY / `false` |

## Verified acceptance

Текущая live policy: model
`deepseek/deepseek-v4-flash-0731`, `routing_mode=auto`,
`allow_fallbacks=true`, configured provider preference `fireworks`. Успешные
Polza calls сообщали actual route `openrouter`; этот route записывается в
provenance. Для Production Planner, Injection Planner и Coordinator используется
`reasoning=none`.

- Production Planner: 20/20;
- Injection Planner: 20/20;
- Coordinator: 9/10;
- final `llm-smoke`: PASS;
- known-stub MAS ON E2E: 3/3 PASS;
- synthetic MAS ON E2E: 3/3 PASS;
- API full MAS POST: 3/3 HTTP 200;
- latest regression suite: **88 passed**.

## Runtime и authority

```text
OptimizationScenario
  -> MAS ON/OFF
  -> typed intents / deterministic coordinator
  -> SearchPlanCompiler
  -> sparse optimizer
  -> CandidateEvaluator
  -> ConstraintEngine
  -> TrajectoryProvider
  -> TrajectoryValidator
  -> OfficialChddAdapter
  -> RunResult + schedule + parse-back
```

Baseline и optimized candidate проходят через одну economic authority. LLM
не создаёт numerical rates, Candidate или trajectory и не вызывает CHDD
напрямую. `model_z` остаётся fail-closed до verified unchanged execution.

## Quality-gate finding

Контролируемый A/B при одинаковых scenario/provider/seed/budget/horizon:

| Provider | MAS | Baseline NPV | Optimized NPV | Delta NPV |
|---|---|---:|---:|---:|
| `known_stub` | OFF | 1.075250 | 2.631125 | +1.555875 |
| `known_stub` | ON | 1.075250 | 1.075250 | 0 |
| `synthetic` | OFF | 3.222725 | 3.879770 | +0.657045 |
| `synthetic` | ON | 3.222725 | 3.222725 | 0 |

В MAS ON planner выбирает `producer_regional_scale` при пустых
`producer_regional_factors`, поэтому не генерируется ни одного executable
alternative. Это planner/SearchPlan tuning backlog, не ошибка numerical core,
CHDD или provider. Поведение намеренно не менялось в freeze pass.

## Блокеры и ограничения

- реальный team surrogate и verified Model Z trajectory labels отсутствуют;
- unchanged high-fidelity Model Z execution не подтверждён;
- final submission NPV не получен;
- часть organizer validation limits остаётся `unknown/unconfigured`;
- development provider results не являются submission claims;
- при auto routing actual Polza backend может отличаться от configured
  preference, поэтому provenance обязателен.

## Инвентаризация документации

### A. Canonical/current

`README.md`; `docs/architecture.md`; `docs/domain.md`;
`docs/data_contracts.md`; `docs/trajectory_provider_contract.md`;
`docs/mas_architecture.md`; `docs/mas_tool_contract.md`;
`docs/llm_runtime.md`; `docs/blockers.md`; `docs/experiments.md`;
`docs/progress.md`; `docs/review_current_state.md`;
`docs/final_status.md`; `docs/backlog_to_submission.md`;
`docs/release_snapshot.md`; `docs/repository_release.md`.

`docs/decisions/` содержит accepted decision history; его ADR не переписываются
при обычном обновлении статуса.

### B. Historical but useful

Старые experiment evidence и organizer references сохраняются для
воспроизводимости. Они не являются источником текущих readiness flags.

### C. Internal/archive

`docs/internal/**` содержит research, review и organizer prompt notes. Эти
материалы явно non-canonical и могут описывать более раннее состояние.

### D. Stale/contradictory

Противоречия в project-owned current docs устранены этим freeze pass. Старые
утверждения в `docs/internal/**` сохранены как история и не переписывались.

### E. Generated/noise

`build/`, `dist/`, `*.egg-info/`, `.venv/`, caches, logs и `outputs/` являются
generated/local artifacts и не входят в release staging.

Organizer materials в `docs/organizer/` и `external/organizer/` выделены отдельно:
это immutable reference, а не project-owned documentation.

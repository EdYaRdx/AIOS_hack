# Текущий статус проекта

## Phase 4D pre-surrogate hardening

Phase 4D implemented: SearchPlan executability diagnostics, one deterministic
rate fallback for schema-valid non-executable MAS plans, role-specific delta
profiles, and reproducible historical Model Z control priors. The fallback
preserves the original intent and provenance and is visible in run reports and
traces. Historical observations remain proposal priors, not hard constraints.

Readiness: `CORE_READY=true`, `OPTIMIZER_READY=true`,
`HISTORICAL_PRIORS_READY=true`, `SEARCHPLAN_EXECUTABILITY_READY=true`,
`LIVE_LLM_READY=true`, `MAS_READY=true`, `API_READY=true`, `UI_READY=true`,
`TEAM_SURROGATE_SLOT_READY=true`, `REAL_SURROGATE_READY=false`,
`HIGH_FIDELITY_MODEL_Z_VERIFIED=false`, `SUBMISSION_READY=false`.

The implementation stops before real surrogate experiments. See
`docs/optimizer_search.md` and `docs/first_surrogate_experiments.md`.

Phase 4D verification: `93 passed`, `compileall` passed, `pip check` reported
no broken requirements, and `git diff --check` passed.

Дата snapshot: 2026-08-30. Документ описывает актуальный pre-surrogate state;
исторические research/review материалы находятся в `docs/internal/`.

## Что работает

| Область | Состояние |
|---|---|
| Source tree | `src/aios_track2/` — единственный редактируемый Python source |
| Domain | Typed state, schedule, trajectory, candidate и reports |
| Model Z I/O | Supported subset parser/writer и ordered same-date command audit |
| Constraints | Hard reject, visible repair, warning и unknown status |
| Provider | Frozen contract, known stub и deterministic synthetic mock |
| Economics | Неизменённый organizer CHDD через `OfficialChddAdapter` |
| Optimizer | Sparse hierarchical search, regions, plateau, cache, dedup, budget, seed |
| Runtime | JSON `OptimizationScenario` и `optimize --scenario` |
| MAS | Live Polza provider boundary, three typed roles, tools и bounded traces |
| Artifacts | Report, manifest, schedule и parser parse-back в `outputs/runs/<run_id>/` |
| Experiment API/UI | FastAPI run/history/report/download API и vanilla console |

## Verified acceptance

Текущая live policy: model `deepseek/deepseek-v4-flash-0731`,
`routing_mode=auto`, `allow_fallbacks=true`; configured preference `fireworks`,
успешные calls сообщали `openrouter`. Production Planner: 20/20, Injection
Planner: 20/20, Coordinator: 9/10, final `llm-smoke`: PASS. Known-stub MAS ON
E2E: 3/3, synthetic MAS ON E2E: 3/3, full MAS API POST: 3/3 HTTP 200.

## Quality signal

Controlled A/B показал development-provider uplift в MAS OFF и
`baseline == optimized` в MAS ON. Причина: MAS SearchPlan может выбрать
`producer_regional_scale` при пустых `producer_regional_factors`, и тогда
alternative candidate не генерируется. Это planner tuning backlog, не дефект
numerical core, CHDD или trajectory provider; в freeze pass не исправлялось.

## Не подтверждено

- real team surrogate и Model Z trajectory labels;
- unchanged high-fidelity Model Z execution;
- полный machine-readable organizer validation profile;
- final submission NPV;
- публичная публикация organizer assets без решения о правах;
- DeepSeek Harness и MCP transport.

## Readiness flags

```text
NUMERICAL_RUNTIME_HARDENED = true
CORE_INTEGRATION_READY = true
SPARSE_HIERARCHICAL_OPTIMIZER_READY = true
LIVE_LLM_PROVIDER_READY = true
POLZA_LIVE_SMOKE_PASSED = true
REAL_LLM_MAS_READY = true
EXPERIMENT_API_READY = true
EXPERIMENT_UI_READY = true
TEAM_SURROGATE_SLOT_READY = true
REAL_SURROGATE_READY = false
HIGH_FIDELITY_MODEL_Z_VERIFIED = false
SUBMISSION_READY = false
```

## Проверки

Последний полный прогон: **88 passed**. Также пройдены `compileall`, `pip
check` и `git diff --check`. `aios-track2 status` завершается с кодом 0 и
показывает локальную конфигурацию Polza и внешние Model Z blockers; acceptance
flags выше являются release evidence и не выводятся из одного лишь наличия
API key.

Следующая development phase не начинается автоматически.

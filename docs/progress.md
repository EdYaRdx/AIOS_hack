# Текущий статус проекта

Дата снимка: 2026-08-29. Это актуальное состояние, а не дневник изменений.
Исторические research/review материалы сохранены в `docs/internal/` и помечены
как noncanonical.

## Что работает

| Область | Состояние |
|---|---|
| Source tree | `src/aios_track2/` — единственный редактируемый Python-источник |
| Domain | Типизированные state, schedule, trajectory, candidate и reports |
| Model Z I/O | Supported subset parser/writer и ordered same-date command audit |
| Constraints | Hard reject, visible repair, warning и unknown/unconfigured status |
| Provider | Frozen contract, known stub и deterministic synthetic mock |
| Economics | Неизменённый organizer CHDD через `OfficialChddAdapter` |
| Optimizer | Sparse hierarchical beam search, regions, plateau, cache, dedup, budget, seed |
| Runtime | JSON `OptimizationScenario` и `optimize --scenario` |
| MAS boundary | Analytics, intents, compiler, facade и deterministic traces |
| Artifacts | `outputs/runs/<run_id>/`: report, manifest, schedule, parse-back |

## Что можно воспроизвести

Успешны offline known-stub и synthetic demo. Run report сравнивает baseline и
optimized через одну authority и сохраняет top-K summaries, provider
provenance, repairs, traces и diagnostics. Результаты маркируются
synthetic/mock и не являются Model Z NPV.

## Что не подтверждено

- High-fidelity unchanged Model Z execution.
- Model Z-trained surrogate и его metrics.
- Полные organizer validation constraints.
- Live LLM MAS, Polza.ai, DeepSeek Harness и MCP.
- Submission UI и public-safe публикация organizer assets.

## Фактическая проверка freeze-снимка

На этой машине зафиксировано:

- project tests: 64 passed;
- `compileall`: успешно;
- `pip check`: `No broken requirements found.`;
- known-stub optimize: exit code 0;
- synthetic demo: exit code 0;
- `git diff --check`: без ошибок.

Точные команды и ограничения приведены в `docs/release_snapshot.md`.
## Phase 4A numerical runtime hardening

Completed in the current working version:

- explicit official CHDD runtime configuration with report provenance;
- deterministic trajectory contract validation before economics;
- separate optimization and evaluation horizons with coverage checks;
- explicit `search_feasible` versus `validation_ready` statuses;
- one injected provider/evaluator identity per run;
- producer/injector role-scoped search events;
- defined NPV percentage semantics for positive, negative, zero, and missing baselines;
- regression evidence for invalid trajectories, CHDD short-circuiting, horizon slicing, economics, provider identity, role isolation, and stable JSON.

`NUMERICAL_RUNTIME_HARDENED=true`.
`CORE_INTEGRATION_READY=true`, `SPARSE_HIERARCHICAL_OPTIMIZER_READY=true`, and
`HARNESS_DOMAIN_BOUNDARY_READY=true` remain true. No surrogate, live LLM/MAS,
MCP, DeepSeek Harness, Polza.ai, UI, MARL, new physics, or new optimizer was
added in this phase.

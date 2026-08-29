# Контракт инструментов MAS

## Статус

Phase 3A фиксирует transport-neutral Python boundary для будущего external
harness. Это не MCP server, не LLM client и не DeepSeek Harness.

## Точка входа

`AiosAgentTools(scenario, provider=None, evaluator=None, region_map=None)`
возвращает project-owned typed values с `to_dict()`:

- `get_scenario_brief()`;
- `get_field_summary()`;
- `get_region_summaries()` и `get_region_summary(region_id)`;
- `get_well_summary(well_id)`;
- `get_search_priors()`;
- `get_constraint_summary()`;
- `get_provider_status()`;
- `compile_search_plan(...)`;
- `evaluate_candidate(candidate)`;
- `run_optimization(...)`;
- `get_run_result()`;
- `export_schedule(candidate, path)`.

Фасад не передаёт наружу tensors, framework classes, provider internals или
непроверенные arbitrary objects.

## Intent vocabulary

`ProductionSearchIntent` и `InjectionSearchIntent` могут содержать
`target_regions`, `candidate_wells`, `priority`, `allowed_events`, `start_date`
и `window_months`. Они описывают направление поиска. Поле `target_rate` в
этих intents отсутствует намеренно.

`ConstraintReview` ограничивает доступные events. `SearchPlanCompiler` не
принимает финальные численные controls от MAS.

## Правила compiler

Compiler проверяет:

- wells и regions существуют в scenario;
- окна лежат внутри `OptimizationScenario.horizon`;
- intent event пересекается с разрешёнными capability;
- producer и injector regional actions не смешиваются молча;
- priority не конфликтует;
- review разрешает запуск.

После проверки получается deterministic `SearchPlan` с provenance. Поля
`producer_regional_factors` и `injector_regional_factors` позволяют управлять
этими направлениями независимо.

## Region boundary

Разрешены explicit map, deterministic spatial grouping и field fallback.
Spatial grouping служит группировкой поиска и не заявляет hydrodynamic
connectivity.

## Stable run result

`RunResult` / `OptimizationRunReport` имеет schema
`aios.track2.run-report.v1`. Он содержит baseline, optimized, top candidates,
official CHDD authority, `baseline_chdd_m`, `optimized_chdd_m`,
`delta_chdd_m`, `delta_chdd_percent`, provider provenance, repairs, violations,
traces, optimizer diagnostics, artifact paths и parse-back status.

Тот же schema экспортируется в JSON для будущего UI. `high_fidelity_verified`
остаётся `false` для synthetic/mock runs.

## Будущий минимальный MCP surface

После отдельного решения и реализации MCP достаточно выставить наружу
read-only analytics, `compile_search_plan`, `evaluate_candidate`,
`run_optimization` и `get_run_result`. MCP должен быть transport adapter, а не
местом для бизнес-логики, optimizer, constraint authority или CHDD formulas.

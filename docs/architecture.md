# Архитектура runtime

## Текущее состояние

`SearchPlanCompiler` сначала создаёт schema-valid plan, затем runtime
проверяет, исполнимы ли его event family, role scope, candidate wells, deltas
и factors для текущего hierarchical generator. Если MAS-план неисполняем,
runtime применяет один deterministic fallback `rate_plateau_change`.
Исходный intent, effective plan, причина fallback и typed diagnostic остаются
в report и trace; второй LLM-вызов не выполняется.

`HistoricalSearchPriors` поставляет evidence из истории Model Z. Профили
`conservative`, `normal` и `wide` влияют только на coverage/order proposals.
`ConstraintEngine` остаётся техническим authority, а
`OfficialChddAdapter` — экономическим authority.

Дата актуального описания: 2026-09-02.

## Канонический flow

```text
UI / CLI / API
       |
       v
OptimizationScenario
       |
       v
MAS ON/OFF
       |
       +--> live MAS: planners/coordinator -> typed intents/decision
       |
       +--> offline: OfflineFieldCoordinator
                     |
                     v
             SearchPlanCompiler
                     |
                     v
        Sparse Hierarchical Optimizer
                     |
                     v
              CandidateEvaluator
                     |
       +-------------+-------------+
       v                           v
ConstraintEngine           TrajectoryProvider
                                   |
                            TrajectoryValidator
                                   |
                             Official CHDD
                                   |
                                RunResult
                                   |
                    ModelZScheduleWriter + parse-back
                                   |
                         wells_schedule.inc
```

Baseline проходит через тот же `CandidateEvaluator`, что и generated
candidates. Optimizer создаёт numerical controls внутри SearchPlan, provider
возвращает trajectory на evaluation horizon, а invalid trajectory не доходит
до CHDD. Report сохраняет baseline, optimized, top-K, diagnostics, traces,
provenance, repairs и artifact status.

## Управляющий слой

- `OptimizationScenario` — canonical runtime input;
- `OfflineFieldCoordinator` — deterministic planning;
- live `Coordinator`, `Production Planner` и `Injection Planner`;
- typed `ProductionSearchIntent`, `InjectionSearchIntent` и
  `CoordinatorDecision`;
- `SearchPlanCompiler` — проверка identifiers, horizon, capabilities, priority
  и provenance.

Live LLM выбирает bounded semantic scope и orchestration intent. Он не задаёт
final rates, не создаёт `Candidate`, не генерирует trajectory, не считает NPV
и не вызывает CHDD. Output LLM не обходит compiler, constraints, provider или
evaluator.

## Численный слой

- `HierarchicalCandidateGenerator` и sparse/beam optimizer;
- `ConstraintEngine` с hard reject, repair, warning и unknown status;
- frozen `TrajectoryProvider` contract;
- `TrajectoryValidator` для shape, coverage, units и provenance;
- неизменённый organizer CHDD через `OfficialChddAdapter`;
- `ModelZScheduleWriter` и parser supported-subset parse-back.

Producer и injector regional actions остаются раздельными capabilities.

## Интерфейсный слой

CLI предоставляет `status`, `inspect-model-z`, `demo`,
`optimize --scenario <path>`, `serve` и `llm-smoke`. FastAPI предоставляет
scenario/provider catalogs, synchronous runs, history, report, trace и
schedule download. UI показывает metrics, validation badges, provenance,
traces, top candidates, diagnostics и run history.

## Model Z и schedule I/O

`ModelZScheduleParser` поддерживает только `WELSPECS`, `DATES`, `WCONPROD`,
`WCONINJE` и `WELOPEN`. Каждая поддерживаемая команда попадает в ordered
`command_events`. Для одной пары date/well effective становится последняя
команда, а предыдущая получает
`overwritten_by_later_same_date_command`; поэтому `SHUT` не исчезает из
аудита. Это supported subset, а не полная Eclipse semantics.

## Граница provider

`TrajectoryProvider` скрывает ML framework types и требует typed trajectory,
verified units, provenance и provider/model/dataset metadata. `known_stub` и
`synthetic_mock` — development-only. `team_surrogate` загружает локальный
provisional WellST artifact только после проверки artifact contract и optional
torch runtime. `model_z` fail-closed до unchanged high-fidelity verification.

## ADR

Accepted ADR фиксируют official CHDD, отсутствие MARL в critical path,
hierarchical action space, trajectory surrogate boundary, непроверенный OPM
Flow и transport-neutral MAS boundary. ADR 0007 фиксирует availability-oriented
LLM routing и provenance. DeepSeek Harness и MCP не являются текущими
зависимостями и не должны забирать business logic из domain/runtime.

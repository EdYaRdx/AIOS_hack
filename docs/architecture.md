# Архитектура

## Phase 4D search hardening

`SearchPlanCompiler` produces a schema-valid plan, then the runtime evaluates
whether its event family, role scope, candidate wells, deltas, and factors are
actually executable by the existing hierarchical generator. A non-executable
MAS plan receives one deterministic `rate_plateau_change` fallback. The
original intent, effective plan, reason, and final result are retained in the
report and trace; no second LLM call is made.

`HistoricalSearchPriors` supplies Model Z control-history evidence and the
`conservative`, `normal`, and `wide` proposal profiles. These values affect
local proposal coverage/order only. `ConstraintEngine` remains the technical
authority and `OfficialChddAdapter` remains the economic authority.

Дата актуального описания: 2026-08-30.

Документ описывает фактический pre-surrogate runtime. Он не означает verified
Model Z physics или submission readiness.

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

В runtime baseline оценивается тем же `CandidateEvaluator`, что и generated
кандидаты. Optimizer создаёт numerical controls внутри SearchPlan, а provider
возвращает trajectory на evaluation horizon. Invalid trajectory не доходит до
CHDD. Final report сохраняет baseline, optimized candidate, top-K, diagnostics,
traces, provenance, repairs и artifact status.

## Control plane

Control plane состоит из:

- `OptimizationScenario` как canonical runtime input;
- `OfflineFieldCoordinator` для deterministic planning;
- live `Coordinator`, `Production Planner` и `Injection Planner`;
- typed `ProductionSearchIntent`, `InjectionSearchIntent` и
  `CoordinatorDecision`;
- `SearchPlanCompiler`, который проверяет identifiers, horizon, event
  capabilities, priority и provenance.

Live LLM выбирает bounded semantic scope и orchestration intent. Он не задаёт
final rates, не создаёт `Candidate`, не генерирует trajectory, не рассчитывает
NPV и не вызывает CHDD напрямую. LLM output не обходит compiler, constraints,
provider или evaluator.

## Numerical plane

Numerical plane состоит из:

- `HierarchicalCandidateGenerator` и sparse/beam optimizer;
- `ConstraintEngine` с hard reject, repair, warning и unknown status;
- frozen `TrajectoryProvider` contract;
- `TrajectoryValidator` для shape, coverage, units и provenance;
- `OfficialChddAdapter`, который вызывает неизменённый organizer CHDD;
- `ModelZScheduleWriter` и supported-subset parser parse-back.

`OfficialChddAdapter` — единственный economic authority проекта. Surrogate или
mock provider может предсказать trajectory, но не заменяет CHDD. Producer и
injector regional actions остаются раздельными SearchPlan capabilities.

## Experiment / interface plane

CLI предоставляет `status`, `inspect-model-z`, `demo`,
`optimize --scenario <path>`, `serve` и `llm-smoke`. FastAPI surface даёт
scenario/provider catalogs, synchronous runs, history, report retrieval, trace
и schedule download. Vanilla UI показывает metrics, validation badges,
provenance, traces, top candidates, diagnostics и run history.

Artifacts создаются в `outputs/runs/<run_id>/`. В Git они не versioned.

## Model Z и schedule I/O

`ModelZScheduleParser` поддерживает только `WELSPECS`, `DATES`, `WCONPROD`,
`WCONINJE` и `WELOPEN`. Каждая поддерживаемая команда сохраняется в ordered
`command_events`. Для одинаковых date/well effective schedule использует
последнюю команду, а предыдущая получает
`overwritten_by_later_same_date_command`; поэтому `SHUT` остаётся в audit.
Это ограниченное правило supported subset, а не заявление о полной Eclipse
semantics.

## Provider boundary

`TrajectoryProvider` скрывает ML framework types и требует typed trajectory,
verified units, provenance и provider/model/dataset version metadata. Текущие
`known_stub` и `synthetic_mock` — development-only. Team surrogate slot
подготовлен, но real model не интегрирован. `surrogate` unavailable без model
artifact, `model_z` fail-closed до unchanged high-fidelity verification.

## ADR и будущие transport layers

Accepted ADR 0001–0006 сохраняют authority: official CHDD, отсутствие MARL в
critical path, hierarchical action space, trajectory surrogate boundary,
непроверенный OPM Flow и transport-neutral MAS boundary. ADR 0007 фиксирует
availability-oriented LLM routing и provenance.

DeepSeek Harness и MCP не являются частью текущего runtime. Они могут быть
добавлены только как orchestration/transport details после отдельного решения;
business logic, optimizer, constraints и CHDD не переносятся в transport.

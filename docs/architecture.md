# Архитектура

## Каноническая схема

```text
Input / Scenario
        |
        v
ScenarioBrief
        |
        v
Future MAS / LLM (не подключено)
        |
        v
Agent Intents
        |
        v
SearchPlanCompiler
        |
        v
SearchPlan
        |
        v
Sparse Hierarchical Optimizer
        |
        v
CandidateEvaluator
        |
   +----+----------------+
   |                     |
   v                     v
ConstraintEngine    TrajectoryProvider
                         |
                      Surrogate
                         |
                         v
                   Official CHDD
                         |
                         v
                    RunResult
                         |
                         v
                wells_schedule.inc

Будущее, сейчас не реализовано:
DeepSeek Harness
        |
        v
        MCP
        |
        v
    AiosAgentTools
```

Схема описывает границы, а не утверждает, что будущие компоненты уже
подключены. Текущая CLI-цепочка начинает с `OptimizationScenario` и использует
`OfflineFieldCoordinator`; live LLM, DeepSeek Harness и MCP в ней отсутствуют.

## Источники истины и полномочия

- `ConstraintEngine` применяет project constraint profile: hard reject,
  visible repair, warning и unknown/unconfigured status.
- `TrajectoryProvider` возвращает trajectory и provenance. Он не рассчитывает
  authoritative economics.
- `OfficialChddAdapter` вызывает неизменённый organizer CHDD. Это единственный
  экономический авторитет для NPV/CHDD в проекте.
- Optimizer создаёт concrete numerical controls и не получает rates от LLM.
- LLM в будущем сможет формулировать ограниченные semantic intents и
  orchestration decisions, но не final rates, NPV, constraints или произвольные
  trajectories.
- DeepSeek Harness в будущем будет слоем orchestration. MCP в будущем будет
  transport/tool boundary. Ни один из них не является business logic,
  optimizer или agent authority.

## Runtime-путь

Для `aios-track2 optimize --scenario <path>` фактический путь такой:

```text
CLI
  -> load_optimization_scenario
  -> build_trajectory_provider
  -> baseline CandidateEvaluator.evaluate
  -> SearchPlanCompiler.compile
  -> HierarchicalCandidateGenerator
  -> OfflineFieldCoordinator
  -> BeamSearchOptimizer
  -> CandidateEvaluator
  -> ConstraintEngine
  -> TrajectoryProvider
  -> OfficialChddAdapter
  -> ranking / best candidate
  -> ModelZScheduleWriter
  -> parser parse-back / semantic validation
  -> OptimizationRunReport / RunResult
```

Hard rejected candidates останавливаются до `TrajectoryProvider`. Repairs
остаются в evaluation и отчёте. Baseline и optimized проходят через один
`CandidateEvaluator` и один `OfficialChddAdapter`.

## Model Z и schedule I/O

`ModelZScheduleParser` читает только поддерживаемое подмножество
`WELSPECS`, `DATES`, `WCONPROD`, `WCONINJE`, `WELOPEN` и сохраняет ordered
`command_events`. При нескольких командах для одной пары date/well effective
schedule использует последнюю команду, а предыдущая помечается
`overwritten_by_later_same_date_command`. Поэтому `SHUT` не теряется из аудита,
но это не заявление о полной Eclipse-семантике.

`ModelZScheduleWriter` создаёт консервативный include-файл. Parse-back
проверяет только supported subset, а не всю физику и не полную validation
организаторов.

## Domain и data boundary

`FieldState`, `ControlSchedule`, `Trajectory`, `Candidate` и reports используют
проверяемые dataclasses. `OptimizationScenario` содержит baseline schedule,
initial state, horizon, constraints, provider, optimizer, risk, MAS mode,
objective, artifacts и region configuration.

Обязательные trajectory fields: `date`, `well_id`, `mode`, `wlpr`, `womr`,
`wwir`, `bhp`, `thp`, `monthly_liquid`, `monthly_oil`, `monthly_injection`,
`weff`. ML framework types через boundary не проходят.

## Optimizer

`HierarchicalCandidateGenerator` и `BeamSearchOptimizer` поддерживают sparse
events, plateau-window changes, regions, selected-well refinement, dedup,
evaluator cache, budget и deterministic seed. Producer и injector regional
actions являются разными событиями. `DifferentialEvolution` существует как
опциональный selected-well utility и по умолчанию выключен.

Исследовательские факты о monthly chronology, 98.69% zero same-mode changes,
historical ranges и sparse conversions хранятся как priors/trust metadata. В
этой версии они не превращены в hard constraints.

## MAS и API

Текущие `AgentRole`, traces, intents и `AiosAgentTools` образуют подготовленный
доменный и инструментальный boundary. `OfflineFieldCoordinator` вызывает
детерминированные numerical tools. `ToolDrivenLlmCoordinator` принимает
структурированную директиву от внешнего reasoner, но реального LLM-клиента нет.
Production/Injection/Constraint/Economics роли не являются пятью автономными
агентами: часть из них сейчас представлена trace и guardrail boundary.

API — минимальный stdlib HTTP status/demo server. Он не является полной UI/API
для настройки сценария, истории запусков и сравнения top candidates.

## Нельзя заявлять

Synthetic/mock provider, `KnownStubTrajectoryProvider` и их CHDD results нужны
для integration evidence. Они не доказывают reservoir physics, unchanged
Model Z execution или verified Model Z NPV.

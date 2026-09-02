# Границы AIOS

## Слои системы

| Слой | Ответственность | Канонический контракт |
|---|---|---|
| L0 Input | Scenario, baseline schedule, state, horizons и config | `OptimizationScenario` |
| L1 Domain | Controls, schedules, trajectories и constraints | project-owned domain types |
| L2 Physical response | Provider и surrogate inference | `TrajectoryProvider` |
| L3 Numerical search | SearchPlan, candidates, feasibility, economics | `SearchPlanCompiler`, `CandidateEvaluator` |
| L4 MAS planning | Production/Injection planners и Coordinator | typed intents |
| L5 Runtime | CLI/API, reports, traces и artifacts | `RunResult` |
| L6 UI | Scenario Inspector и result console | FastAPI endpoints |

## Канонический поток

```text
OptimizationScenario
  -> MAS ON/OFF
  -> typed intents / SearchPlanCompiler
  -> sparse hierarchical optimizer
  -> ConstraintEngine
  -> replaceable TrajectoryProvider
  -> TrajectoryValidator
  -> TrajectoryConstraintEngine
  -> CandidateEvaluator / OfficialChddAdapter
  -> candidate ranking
  -> RunResult / wells_schedule.inc
```

MAS выбирает scope поиска. Optimizer создаёт конкретные controls. Provider
предсказывает trajectory. `ConstraintEngine` проверяет controls и сохраняет
repairs, а `TrajectoryConstraintEngine` отдельно проверяет известные ограничения
результата. `OfficialChddAdapter` является единственным authority экономики и
используется одинаково для baseline и optimized candidate.

## Authority boundaries

LLM и neural model не могут:

- назначать authoritative final rates;
- создавать финальный `Candidate` напрямую;
- генерировать trajectory вне `TrajectoryProvider`;
- вызывать CHDD напрямую;
- выбирать финальный schedule вне численного ranking path.

`SearchPlanCompiler` остаётся обязательной границей между MAS и optimizer.
Bounded MAS review может запросить одну typed scope refinement; суммарно разрешены
не более двух численных итераций. При недоступном LLM runtime сохраняет
deterministic offline path.

## Evidence и ограничения

Knowledge state ограничений - `known`, `unknown`, `not_applicable`. Unknown
organizer data не заменяется guessed constants. `START` создаётся только для well
с известным active control до search window. Исторические Model Z ranges и
monthly statistics остаются search priors, а не hard constraints.

Readiness и explanation строятся из наблюдаемого runtime evidence. Они не
показывают chain-of-thought и не выдают provisional surrogate за high-fidelity
Model Z. DeepSeek Harness, MCP и Polza transport могут изменяться за этой
границей, не забирая domain или numerical authority.

# Граница AIOS

## Слои системы

| Слой | Назначение | Владелец истины |
|---|---|---|
| L0. Вход | `OptimizationScenario`, baseline schedule, horizon и config | Валидатор сценария |
| L1. Домен | Состояния, controls, schedules, trajectories и constraints | Типизированные доменные контракты |
| L2. Physical response | `TrajectoryProvider`, включая `team_surrogate` | Только прогноз trajectory |
| L3. Численный поиск | SearchPlan, генерация candidates, evaluator и CHDD | Controls, feasibility и economics |
| L4. MAS planning | Coordinator, Production Planner, Injection Planner | Ограниченный typed intent |
| L5. Runtime | CLI/API, отчёты, traces и artifacts | Provenance и жизненный цикл запуска |
| L6. Интерфейс | FastAPI/UI и CLI-команды | Взаимодействие пользователя |

## Канонический поток

```text
OptimizationScenario
  -> MAS ON/OFF
  -> typed intents / SearchPlanCompiler
  -> sparse optimizer
  -> ConstraintEngine
  -> TrajectoryProvider
  -> TrajectoryValidator
  -> CandidateEvaluator / OfficialChddAdapter
  -> лучший candidate
  -> wells_schedule.inc и RunResult
```

MAS определяет, где и как искать. Optimizer создаёт конкретные controls.
Surrogate прогнозирует physical response. `ConstraintEngine` владеет hard
feasibility и repairs. `OfficialChddAdapter` является единственным authority
для экономики.

## Границы authority

Ни LLM, ни neural model не могут:

- назначать authoritative final rates;
- создавать финальный `Candidate`;
- генерировать trajectory вне `TrajectoryProvider`;
- вызывать CHDD напрямую;
- выбирать финальный schedule.

Текущий MAS — project-owned typed Python runtime поверх Polza. DeepSeek
Harness и MCP не являются текущими зависимостями. Будущий transport должен
оставаться за той же domain boundary и не забирать business logic.

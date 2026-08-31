# Архитектура MAS

## Что реализовано

Текущий MAS — project-owned typed Python runtime с deterministic offline
coordinator и live Polza path из трёх bounded ролей. MCP и DeepSeek Harness не
подключены.

```text
внешний harness (будущее, не подключён)
                 |
         AiosAgentTools facade
                 |
   ScenarioAnalytics / typed intents
                 |
        SearchPlanCompiler
                 |
 OptimizationScenario -> SearchPlan -> optimizer
                 |
 OfflineFieldCoordinator -> CandidateEvaluator
                 |                    |
                 v                    v
           live traces/report  constraints -> provider -> CHDD
                                      |
                                  RunResult
```

## Ответственность

- `OptimizationScenario` содержит baseline, state, horizon, constraints,
  provider, optimizer, risk, MAS mode, objective, artifacts и regions;
- `ScenarioAnalytics` читает факты и выдаёт typed summaries, не выбирая rates;
- Production/Injection intents задают scope и semantic intent без final rates;
- `SearchPlanCompiler` проверяет identity, horizon, capabilities и provenance;
- Optimizer создаёт concrete numerical controls;
- `ConstraintEngine` и `OfficialChddAdapter` сохраняют свою authority;
- traces показывают вызовы tools, но сами по себе не доказывают автономность.

## Роли

В коде есть `Coordinator`, `Production Planner` и `Injection Planner`. В live
режиме каждый возвращает отдельный structured output; в offline режиме
planning traces deterministic. Constraint и economics остаются numerical tools.
Это не communication между 103 агентами и не пять независимых LLM.

## LLM boundary

LLM интерпретирует scenario, выбирает bounded scope и координирует search.
Он не считает NPV, не заменяет surrogate, optimizer, constraints или CHDD, не
создаёт Candidate и не владеет final rates. `SearchPlanCompiler` всегда остаётся
между intent и optimizer.

## Provider, economics и failure policy

MAS не видит ML framework types и не заменяет `TrajectoryProvider`.
`OfficialChddAdapter` — единственный economic authority. Predicted и synthetic
trajectories не становятся high-fidelity Model Z result.

`POLZA_API_KEY` читается из environment через единую config boundary и не
сериализуется в report, frontend, trace или error body. MAS OFF offline. MAS ON
без ключа даёт `LLM_CONFIGURATION_ERROR`, недоступный backend —
`LLM_PROVIDER_UNAVAILABLE`, invalid structured output — `LLM_OUTPUT_INVALID`.

## Будущие transport layers

DeepSeek Harness и MCP могут появиться только как transport/orchestration
details после отдельного решения. Они не должны содержать business logic,
optimizer, constraints или CHDD formulas.

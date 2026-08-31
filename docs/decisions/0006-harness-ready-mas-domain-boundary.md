# ADR 0006: Harness-ready MAS domain boundary

## Статус

Accepted.

## Контекст

В проекте есть deterministic offline optimizer и typed MAS coordinator.
Будущему external harness нужны стабильные runtime inputs, read-only
analytics, bounded search intents и serializable run result. External agents не
должны становиться источником final rates, constraint truth, provider internals
или economic authority.

## Решение

Transport-neutral domain boundary состоит из:

- `OptimizationScenario` — canonical runtime input;
- `ScenarioAnalytics` — project-owned typed summaries;
- production/injection intents без final target rates;
- `SearchPlanCompiler` — identity, horizon, capability intersection и
  provenance до existing generator;
- раздельных producer/injector regional events;
- `AiosAgentTools` без LLM, MCP, Node или framework types;
- `RunResult` / `OptimizationRunReport` с baseline/top-K, repairs, traces и
  official CHDD authority.

Допустимы explicit region maps, deterministic spatial grouping и field
fallback. Spatial grouping не является hydrodynamic connectivity claim.

## Последствия

Boundary позволяет внешнему harness читать и запрашивать bounded work по
stable JSON contracts. На момент принятия ADR planning traces были
детерминированными placeholders; текущий live MAS реализован поверх той же
границы и не меняет её authority.

DeepSeek Harness и MCP не являются частью текущей реализации и могут быть
добавлены только как transport details.

# ADR 0006: Harness-ready MAS domain boundary

## Статус

Accepted

## Контекст

В проекте есть deterministic offline optimizer и тонкий MAS coordinator.
Будущему external harness нужны стабильные runtime inputs, read-only analytics,
bounded search intents и serializable run result. External agents не должны
становиться источником final rates, constraint truth, provider internals или
economic authority.

## Решение

Расширить hierarchical action boundary из ADR 0003 transport-neutral domain
слоем:

- `OptimizationScenario` — canonical runtime input;
- `ScenarioAnalytics` — project-owned typed summaries;
- production/injection intents задают scope и semantic search intent без final
  target rates;
- `SearchPlanCompiler` проверяет identity, horizon, capability intersection и
  provenance до запуска существующего generator;
- producer/injector regional scale — разные events, rates принадлежат optimizer;
- `AiosAgentTools` не передаёт LLM, MCP, Node или framework types;
- `RunResult` / `OptimizationRunReport` сохраняет baseline и optimized через
  тот же CandidateEvaluator и official CHDD authority.

Допустимы explicit region maps, deterministic spatial grouping и field fallback.
Spatial grouping не является hydrodynamic connectivity claim.

Решение сохраняет ADR 0001–0005 и не заменяет их authority.

## Последствия

Будущий harness сможет читать и запрашивать bounded work по stable JSON
contracts. В отчёте доступны baseline/top-K, repairs, provenance, traces и
hard rejection до provider invocation. Planning traces пока deterministic
placeholders; live agent behavior не реализован.

Никакого high-fidelity Model Z claim из этого boundary не следует.

## Не входит в решение

DeepSeek Harness, MCP, Node/TypeScript, Polza.ai, live prompts, surrogate
training, risk calibration, optimizer redesign и new reservoir physics.

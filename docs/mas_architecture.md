# Граница MAS

## Что есть сейчас

Текущая стадия — минимальная live MAS поверх подготовленного доменного и
инструментального boundary. В коде есть deterministic offline coordinator,
three-role Polza path, typed roles, bounded tool loop, traces, intents и facade.
MCP и DeepSeek Harness не подключены.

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

- `OptimizationScenario` владеет baseline schedule, state, horizon, constraints,
  provider, optimizer, risk, MAS mode, objective, artifacts и regions.
- `ScenarioAnalytics` читает факты и выдаёт typed summaries. Он не выбирает
  rates и не мутирует schedule.
- `ProductionSearchIntent` и `InjectionSearchIntent` задают scope и semantic
  search intent, но не final target rates.
- `SearchPlanCompiler` проверяет identity, horizon, event capabilities,
  priorities и provenance перед optimizer.
- Optimizer создаёт concrete numerical controls.
- `ConstraintEngine` и `OfficialChddAdapter` сохраняют свои authority.
- Traces отражают вызовы tools; наличие trace не означает автономного агента.

## Роли

`AgentRole` содержит Field Coordinator, Production Planning, Injection/PPD
Planning, Constraint/Safety и Economics/Verification. В offline runtime
planning traces остаются deterministic. В live runtime Coordinator, Production
Planner и Injection Planner делают отдельные structured LLM calls. Constraint и
Economics остаются реальными numerical tools. Это не пять независимых LLM
agents и не agent-per-well communication.

## LLM boundary

`LlmProvider` — project-owned provider-neutral contract. `PolzaLlmProvider`
использует OpenAI-compatible HTTP API и model
`deepseek/deepseek-v4-flash-0731`. Production policy использует
`routing_mode=auto` и `allow_fallbacks=true`; configured provider остаётся
preference, а фактический route сохраняется в provenance. Strict provider
pinning с `routing_mode=strict` и `allow_fallbacks=false` предназначена для
benchmark/debug policy и fail-closed при подтверждённом mismatch.
`LiveMasRunner` валидирует final JSON локально через Pydantic, разрешает один
repair retry и вызывает только allowlisted `AiosAgentTools`.

## Provider и economics

MAS не видит ML framework types и не заменяет `TrajectoryProvider`. Trajectory
имеет provenance и version metadata. Экономическое значение считается только
через organizer `OfficialChddAdapter`; synthetic/mock или predicted input не
становится high-fidelity Model Z result.

## Security and failure policy

`POLZA_API_KEY` читается только из environment. Ключ не сериализуется в
provenance, frontend, logs или error body. MAS OFF полностью offline. MAS ON без
ключа даёт `LLM_CONFIGURATION_ERROR`, недоступный backend —
`LLM_PROVIDER_UNAVAILABLE`, повторно invalid output — `LLM_OUTPUT_INVALID`.
Silent deterministic fallback не используется.

## Не входит в Phase 4B

В Phase 4B не входят DeepSeek Harness, MCP transport, Node/TypeScript bridge,
surrogate training, risk calibration и optimizer redesign. Polza.ai остаётся
заменяемой provider option, а live MAS использует её текущую реализацию только
при наличии environment key.

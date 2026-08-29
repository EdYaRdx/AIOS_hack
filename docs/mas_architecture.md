# Граница MAS

## Что есть сейчас

Текущая стадия — подготовленный доменный и инструментальный boundary для
будущей MAS. В коде есть deterministic offline coordinator, typed roles,
traces, intents и facade. Live LLM/MCP/DeepSeek Harness не подключены.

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
          traces/report       constraints -> provider -> CHDD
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
Planning, Constraint/Safety и Economics/Verification. В текущем runtime первые
две planning traces — deterministic placeholders. Constraint и Economics
проявляются через реальные numerical tools. Это не пять независимых LLM agents
и не agent-agent communication.

## Будущий LLM boundary

`StructuredReasoner` может выбрать разрешённые orchestration actions. Его
директива не содержит rates, trajectories, NPV или constraint overrides.
`ToolDrivenLlmCoordinator` проверяет request id и обязательные optimization /
verification actions, затем вызывает тот же offline numerical path. Concrete
LLM client отсутствует.

## Provider и economics

MAS не видит ML framework types и не заменяет `TrajectoryProvider`. Trajectory
имеет provenance и version metadata. Экономическое значение считается только
через organizer `OfficialChddAdapter`; synthetic/mock или predicted input не
становится high-fidelity Model Z result.

## Не входит в freeze-review

В этот аудит не входят реализация Polza.ai, DeepSeek Harness, MCP transport,
Node/TypeScript bridge, live prompts и agent communication. Это scope boundary
текущего freeze-review, а не утверждение, что live LLM/MAS не нужна до
submission. Functional live LLM/MAS и submission UI находятся в P0/P1 backlog.
DeepSeek Harness и MCP — условный P1 после spike; Polza.ai — заменяемая
provider option. Surrogate training, risk calibration и optimizer redesign
остаются отдельными задачами.

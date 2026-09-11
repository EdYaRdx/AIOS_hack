# AIOS Track 2 MAS contract

The runtime exposes one bounded planning boundary. Production Planner and
Injection Planner are independent logical invocations with separate role
prompts and role-scoped context. The Coordinator receives both typed intents,
records conflicts, and returns a typed bounded decision. `SearchPlanCompiler`
then produces the executable search plan.

```mermaid
sequenceDiagram
    participant P as Production Planner
    participant I as Injection Planner
    participant C as Coordinator
    participant K as SearchPlanCompiler
    participant O as Numerical optimizer
    participant E as Constraints / surrogate / Official CHDD
    P->>P: producer-scoped context
    I->>I: injector-scoped context
    P-->>C: ProductionSearchIntent
    I-->>C: InjectionSearchIntent
    C->>C: compare scopes and record conflicts
    C-->>K: CoordinatorDecision
    K-->>O: typed SearchPlan
    O->>E: rates, constraints, trajectory, Official CHDD
```

LLM agents may choose bounded wells/regions, direction, intent class,
priorities, stop/continue, and search strategy. They cannot emit authoritative
rates, trajectories, rankings, CHDD/NPV, or bypass constraints. The numerical
optimizer and `OfficialChddAdapter` remain authoritative.

There are two honest MAS modes:

```text
POLZA_API_KEY absent -> offline typed planners -> coordinator -> SearchPlan
POLZA_API_KEY present -> live Polza planners -> coordinator -> SearchPlan
```

If a live call fails, the report records `LIVE_FAILED`, `OFFLINE_FALLBACK`, and
`DETERMINISTIC_COVERAGE`; it never labels the fallback as a successful live
run. The demo preset is `configs/mas_live_demo.json`.

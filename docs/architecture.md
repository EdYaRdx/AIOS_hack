# Архитектура runtime

## Назначение

Система ищет допустимые изменения управления 103 скважинами на заданном
горизонте. Численный цикл остаётся детерминированным и проверяемым:
планирование отделено от генерации controls, physical response отделён от
экономической формулы.

## Production boundary update

MAS may propose regions, wells, roles, action families, and
exploration/exploitation intent. `SearchPlanCompiler` validates the typed
intent and records safe repairs before numerical compilation. The optimizer
admits a deterministic STOP/RATE DOWN/RATE UP coverage floor when the cap
allows it. Surrogate committee diagnostics use same-candidate within-model
rank/sign evidence only; Official CHDD and the trajectory provider boundaries
are unchanged.

~~~mermaid
flowchart TD
    A[OptimizationScenario] --> B{MAS}
    B --> C[Production Planner]
    B --> D[Injection Planner]
    B --> E[Coordinator]
    C --> F[Typed intents]
    D --> F
    E --> F
    F --> G[SearchPlanCompiler]
    G --> H[SearchPlan]
    H --> I[Sparse hierarchical optimizer]
    I --> J[ConstraintEngine]
    J --> K[TrajectoryProvider]
    K --> L[TrajectoryValidator]
    L --> M[CandidateEvaluator]
    M --> N[OfficialChddAdapter]
    N --> O[RunResult]
    O --> P[ModelZScheduleWriter]
    O --> Q[run_report.json / traces / diagnostics]
    P --> R[wells_schedule.inc]
    S[PhysicalVerificationService] --> T[Strict OPM Flow]
    T --> N
~~~

## Канонический runtime flow

1. <code>OptimizationScenario</code> содержит baseline schedule, initial state,
   horizon, constraints, provider, optimizer, risk, MAS, objective и artifact
   configuration.
2. В режиме MAS ON typed planners и coordinator формируют bounded intents.
   В MAS OFF используется deterministic plan.
3. <code>SearchPlanCompiler</code> проверяет identity, horizon, action families,
   role scope и candidate wells, затем создаёт executable <code>SearchPlan</code>.
4. Hierarchical optimizer генерирует sparse candidates: discrete events,
   regional actions и bounded per-well corrections.
5. <code>ConstraintEngine</code> отклоняет или ремонтирует controls. Repairs
   остаются в audit trail.
6. <code>TrajectoryProvider</code> строит trajectory. <code>TrajectoryValidator</code>
   проверяет даты, wells, finite/non-negative fields, units, provenance и
   metadata. При провале CHDD не вызывается.
7. <code>CandidateEvaluator</code> вызывает immutable organizer CHDD через
   <code>OfficialChddAdapter</code>. Тот же authority используется для baseline и
   candidate.
8. Ranking выбирает лучший допустимый candidate, сохраняет top-K, diagnostics,
   MAS trace и provenance.
9. <code>ModelZScheduleWriter</code> пишет supported-subset schedule и выполняет
   parser semantic validation/parse-back. Это не заменяет physical replay.

## Границы ответственности

| Компонент | Делает | Не делает |
|---|---|---|
| MAS / LLM | scope, priorities, typed intent, coordination | не задаёт final rates, не считает CHDD |
| SearchPlanCompiler | bounded, validated executable scope | не оптимизирует и не симулирует |
| Optimizer | concrete controls и candidate set | не заменяет constraint/economic authority |
| ConstraintEngine | admissibility и deterministic repairs | не прогнозирует reservoir |
| TrajectoryProvider | future trajectory + provenance | не считает authoritative NPV |
| TrajectoryValidator | structural/semantic provider checks | не лечит плохие данные молча |
| OfficialChddAdapter | organizer CHDD/NPV и decomposition | не моделирует физику |
| ModelZScheduleWriter | schedule artifact и parse-back | не подтверждает OPM physics |
| PhysicalVerificationService | approved current-incumbent Strict OPM lane; H14 remains historical | не участвует в normal optimizer path |

## MAS boundary

В системе есть Production Planner, Injection Planner и Coordinator. В live
режиме они используют общий <code>PolzaLlmProvider</code> и typed structured
outputs. В offline режиме planning traces детерминированы. MAS контролирует
bounded search intent; <code>SearchPlanCompiler</code> всегда остаётся прослойкой
между intent и optimizer.

MARL не является primary numerical engine. DeepSeek Harness и MCP не являются
текущими runtime-зависимостями.

## Provider boundary

Поддерживаются:

| Provider | Назначение | Физический статус |
|---|---|---|
| <code>known_stub</code> | predefined cases | не Model Z physics |
| <code>synthetic_mock</code> | deterministic development mock | не Model Z physics |
| <code>team_surrogate</code> | WellST artifact trajectory prediction | provisional pretrain |
| <code>model_z</code> | fail-closed placeholder | unavailable |

Surrogate решает screening/search problem: <code>FieldState + ControlSchedule ->
Trajectory</code>. Он не выбирает финальный schedule и не заменяет strict OPM.

## Physical verification boundary

<code>PhysicalVerificationService</code> запускается только явно и только для
identity из approved physical-incumbent registry. Текущий product incumbent —
<code>R1-W6-RATE195</code>; <code>H14-001</code> остаётся историческим compatibility
evidence. Service использует immutable organizer inputs, fresh work directory,
pinned OPM image и upstream replay pipeline. Его результат имеет
уровень <code>PROVISIONAL_STRICT_OPM</code> и не перезаписывает predicted
<code>RunResult</code>. Подробности: [physical-verification.md](physical-verification.md).

## Security boundary

<code>POLZA_API_KEY</code> читается через единую config boundary и не попадает в
RunResult, trace, API response, HTML, JS или exception body. Browser clients
передают только approved scenario id и bounded numeric overrides.

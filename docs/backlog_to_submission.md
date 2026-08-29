# Backlog до submission

## P0 — без этого решение не готово

| Задача | Почему | Зависимость | Критерий готовности |
|---|---|---|---|
| Verified unchanged-Model-Z run | Без него нет physical authority и final claim | Совместимый simulator, Model Z originals | Воспроизводимый run с version/configuration, validated outputs и сохранённым evidence |
| Подключить реальный surrogate через TrajectoryProvider | Нужны forecasts для optimizer | Labels, model artifact, units и conformance tests | Provider проходит contract tests, сообщает provenance/version и даёт trajectory на согласованном horizon |
| Organizer validation profile | Сейчас часть limits unknown | Machine-readable limits от организаторов | Final candidate проходит полный validation, unknown limits отсутствуют или явно разрешены |
| Functional live LLM/MAS path | Это часть целевого submission solution, а не только будущая идея | Stable intents, compiler, tools, validated provider и authority boundaries | Реальный LLM проходит tool loop, выдаёт только structured intent/orchestration, а numerical path сохраняет constraints и official CHDD |

## P1 — нужно для качественной сдачи

| Задача | Почему | Зависимость | Критерий готовности |
|---|---|---|---|
| Submission UI для scenario и run report | Нужна понятная демонстрация результата | Stable RunResult, validated provider | UI показывает input, provider, baseline/optimized/delta, diagnostics, traces, top-K и schedule download |
| NPV/CHDD evidence run | Нужна проверяемая экономическая история | Verified provider и validation profile | Baseline и optimized посчитаны одним official CHDD, сохранены seed, versions и artifacts |
| Release decision по organizer assets | GitLab/public scope зависит от прав и размера | Подтверждение organizer terms команды | Зафиксирован private/public вариант, assets policy и способ bootstrap без случайной публикации |
| DeepSeek Harness implementation option | Может быть целевым orchestration runtime, но не должен добавляться без проверки необходимости | Небольшой spike и stable domain boundary | Spike подтверждает использование; Harness подключён без переноса business logic в transport |
| MCP при использовании Harness | Нужен только как transport/tool detail, если Harness выбран | Подтверждённый Harness и tool contract | MCP экспортирует typed tools, не содержит optimizer, constraints или CHDD formulas |
| Polza.ai provider option | Может дать LLM provider, но не является обязательной архитектурной зависимостью | Выбранный live LLM path и provider contract | Опция подключается/заменяется без изменения numerical core; отсутствие Polza не блокирует архитектуру |

## P2 — только если останется время

| Задача | Почему | Зависимость | Критерий готовности |
|---|---|---|---|
| Калибровать risk/OOD | Снизит риск выбора OOD candidate | Verified labels | Есть leakage-safe validation и документированные thresholds/penalties |
| Проверить region/action tuning | Может улучшить поиск | Реальные Model Z trajectories | Reproducible comparison при том же budget и без hardcoding priors |

## DEFERRED — после хакатона / не нужно сейчас

| Задача | Почему | Зависимость | Критерий готовности |
|---|---|---|---|
| MARL, новый optimizer и новая physics | Нет evidence, labels и необходимости менять critical path | Verified benchmark и simulator | Отдельный experiment/ADR с доказанным выигрышем |
## Completed Phase 4A

Numerical runtime hardening is complete: explicit economic configuration,
pre-CHDD trajectory validation, separate optimization/evaluation horizons,
provider identity checks, role-scoped events, and defined NPV percentage
semantics are now covered by deterministic tests. This does not make mock or
synthetic runs high-fidelity or submission-ready.

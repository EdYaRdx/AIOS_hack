# ADR 0003: Hierarchical mixed-variable action space

## Статус

Accepted

## Контекст

Задача требует sequences с opening, stopping, rate changes и
producer-to-injector conversion при соблюдении constraints. Решение должно
масштабироваться по wells и сложности scenario.

Flat representation растёт примерно как `wells x time x control variables` и
содержит много low-value комбинаций. Дискретные дорогие interventions
предположительно sparse относительно bounded corrections. Benchmark flat vs
hierarchical пока отсутствует; точные regions, time resolution, bounds и
repair rules не определены экспериментально.

## Решение

По умолчанию не оптимизировать все wells независимо в каждый timestep как flat
vector. Использовать hierarchical mixed-variable action space:

- upper level: START, STOP, producer-to-injector и другие sparse discrete
  interventions;
- regional level: production targets, injection targets и validated
  pressure-support targets;
- lower level: bounded per-well corrections.

## Обоснование и последствия

Разделение sparse interventions, regional allocation и local correction
уменьшает effective dimensionality и сохраняет local control. Цена — allocation
logic, reconciliation и deterministic разрешение cross-level conflicts.
Плохие regions или bounds могут исключить хорошие решения.

## Рассмотренные альтернативы

- Flat per-well/per-time vector — отклонён как default из-за dimensional growth.
- Только field aggregates — не хватает local well control.
- Только independent per-well controllers — плохо задают field/regional
  coordination.

## Evidence

Organizer technical assignment и onboarding materials в `docs/organizer/`. В
репозитории нет numerical benchmark action-space representations.

## Условия пересмотра

Пересмотр возможен при validated experiment с лучшим feasible result в том же
compute budget или при organizer requirement другой granularity.

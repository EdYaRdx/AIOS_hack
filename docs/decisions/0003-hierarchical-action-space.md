# ADR 0003: Иерархическое mixed-variable action space

## Статус

Accepted.

## Контекст

Задача требует sequences с opening, stopping, rate changes и
producer-to-injector conversion при соблюдении constraints. Flat
representation растёт примерно как `wells x time x control variables` и
содержит много low-value комбинаций.

## Решение

По умолчанию не оптимизировать все wells независимо на каждом timestep как
flat vector. Использовать hierarchical mixed-variable action space:

- upper level: `START`, `STOP`, conversion и другие sparse discrete events;
- regional level: production targets, injection targets и validated
  pressure-support targets;
- lower level: bounded per-well corrections.

## Обоснование и последствия

Разделение sparse interventions, regional allocation и local correction
уменьшает effective dimensionality и сохраняет local control. Цена — allocation
logic, reconciliation и deterministic cross-level conflict resolution.
Плохие regions или bounds могут исключить хорошие решения.

## Evidence и пересмотр

Evidence: organizer technical assignment и onboarding materials. В репозитории
нет numerical benchmark альтернативных action-space representations.
Пересмотр возможен при validated experiment с лучшим feasible result в том же
compute budget или при organizer requirement другой granularity.

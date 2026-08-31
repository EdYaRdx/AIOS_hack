# ADR 0004: Surrogate предсказывает trajectories

## Статус

Accepted.

## Контекст

Learned surrogate нужен для ускорения prediction поведения месторождения и
control decisions. Physical prediction должна быть отделима от economic
formula, а organizer validation требует valid control sequences и economic
result.

## Решение

Primary surrogate task:

```text
FieldState + ControlAction
    -> future physical / operational trajectory
    -> constraints
    -> official CHDD
    -> NPV
```

Возможные outputs: `WOMR`, `WLPR`, `WWIR`, `BHP`, `THP`, well state и другие
поля, нужные constraints и official CHDD. Authoritative NPV рассчитывает
только deterministic official CHDD. Direct neural NPV допустим только как
auxiliary experimental signal.

## Последствия и пересмотр

Trajectory interface позволяет проверять physical fields, constraints и
временные ошибки, сохраняя deterministic economics. Цена — multi-output
temporal prediction, aligned labels и uncertainty control.
Пересмотр нужен, если verified data покажут, что trajectory не восстанавливает
required CHDD inputs, либо organizer изменит authoritative pipeline.

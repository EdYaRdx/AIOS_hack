# ADR 0004: Surrogate предсказывает trajectories

## Статус

Accepted

## Контекст

Track 2 предполагает learned surrogate для ускорения prediction поведения
месторождения и control decisions. Organizer validation требует valid control
sequences и economic result; physical prediction должна оставаться отделимой от
экономической формулы.

В репозитории нет trained surrogate, trajectory benchmark, direct-NPV
benchmark или проверенных feature/target/horizon/uncertainty schema.
Доступность и качество simulator labels неизвестны.

## Решение

Primary surrogate task:

```text
FieldState + ControlAction
    -> future physical / operational trajectory
```

Возможные outputs: WOMR, WLPR, WWIR, BHP, THP, well state и другие поля,
нужные constraints и official CHDD.

```text
state + actions
    -> trajectory surrogate
    -> constraints
    -> official CHDD
    -> NPV
```

Authoritative NPV рассчитывает только deterministic official CHDD. Direct
neural NPV допустим лишь как auxiliary experimental signal.

## Обоснование и последствия

Trajectory interface позволяет проверять физические поля, constraints и
ошибки по времени, сохраняя deterministic economics. Цена — сложность
multi-output temporal prediction, aligned labels и контроля uncertainty.

## Рассмотренные альтернативы

- Direct neural NPV как authority — отклонено, потому что обходит diagnostics и
  дублирует official economics.
- Только repeated high-fidelity simulation — пока не подходит как critical
  path: accelerated learned prediction требуется задачей, а verified simulator
  path не решён.

## Evidence

Organizer assignment, onboarding, CHDD methodology и
`external/organizer/chdd/original/extracted/CHDD_PYTHON/chdd_model.py`. Численного
surrogate evidence в репозитории нет.

## Условия пересмотра

Пересмотр нужен, если verified data покажут, что trajectory не восстанавливает
required constraints/CHDD inputs, либо organizer изменит authoritative pipeline.

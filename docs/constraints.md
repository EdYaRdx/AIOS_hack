# Контракт ограничений

## Knowledge state

`ConstraintEngine` явно различает три состояния:

| Состояние | Смысл |
|---|---|
| `known` | Значение или правило задано проектом и проверено runtime |
| `unknown` | Organizer parameter не предоставлен; значение не угадывается |
| `not_applicable` | Ограничение не включено для текущего сценария или роли |

Unknown constraint не превращается в подтверждённую feasibility. Для
development-run допускается продолжить расчёт с `feasible=true`, если нет
известного hard reject, но `validation_ready` и `submission_feasible` остаются
`false`. Это позволяет отлаживать pipeline без заявления о submission validity.

## Два этапа проверки

1. До provider `ConstraintEngine` проверяет control schedule, выполняет только
   аудированные repairs и отклоняет известные hard violations.
2. После provider `TrajectoryConstraintEngine` проверяет известные rate, pressure
   и field-cap ограничения по trajectory. При hard violation CHDD не вызывается.

`TrajectoryValidator` остаётся отдельной structural/schema/provenance проверкой и
не подменяется экономическим или физическим constraint gate.

## START и conversions

`START` восстанавливает предыдущий известный active control только если он есть
до начала search window. Если well был shut с самого начала, START candidate не
генерируется. Producer/injector role scopes компилируются независимо.

Mode conversion является отдельным явно конфигурируемым правилом. Исторические
наблюдения Model Z, диапазоны rates и частота monthly changes не становятся
скрытыми hard constraints.

## Initial state

`FieldState.metadata` содержит версию контракта, дату, source, fidelity,
feature schema, ordering/hash, state hash, units и признак
`dynamic_values_available`. `schedule_modes` означает demo/default state, а не
verified dynamic observation. Provider обязан завершаться typed error, если
artifact требует отсутствующие признаки.

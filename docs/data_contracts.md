# Контракты данных

## Входной Model Z schedule

| Keyword | Интерпретация проекта |
|---|---|
| `WELSPECS` | id скважины, group и grid `i/j` location |
| `DATES` | effective schedule date |
| `WCONPROD` | producer status, control mode и liquid target |
| `WCONINJE` | injector status и water injection target |
| `WELOPEN` | явное состояние `shut` |

Parser поддерживает только этот subset. Остальная deck physics остаётся в
неизменённом organizer original.

## Команды одной даты

Parser сохраняет каждую поддерживаемую команду в `command_events` с
`sequence_index`, keyword и control. Для одной пары date/well последняя команда
становится effective control, а предыдущие получают
`overwritten_by_later_same_date_command=true`. Так сохраняется audit `SHUT`,
который иначе потерялся бы при обычном dictionary overwrite.

Это ограниченное правило для supported subset, а не полная Eclipse command
semantics.

## `TrajectoryPoint`

| Поле | Назначение |
|---|---|
| `wlpr` | liquid production rate и official `WLPR` |
| `womr` | oil production rate и official `WOMR` |
| `wwir` | water injection rate и official `WWIR` |
| `bhp`, `thp` | pressure diagnostics и configured constraints |
| `monthly_liquid` | explicit total для `WLPT_Diff` |
| `monthly_oil` | explicit total для `WOMT_Diff` |
| `monthly_injection` | explicit total для `WWIT_Diff` |
| `weff` | operating efficiency и official `WEFF` |

Boundary units: `wlpr` и `wwir` — `m3/day`; `womr` — organizer-compatible oil
rate unit; monthly fields — totals, совместимые с CHDD `*_Diff`; `bhp` и `thp`
обязаны иметь provider-declared pressure units. Monthly totals нельзя молча
выводить как rate, умноженный на число дней.

## Official CHDD boundary

Adapter передаёт organizer implementation:

```text
DATA, well, WLPT, WLPR, WOMT, WOMR, WWIR, WWIT,
THP, BHP, WEFF, WLPT_Diff, WOMT_Diff, WWIT_Diff
```

`OfficialChddAdapter` возвращает total CHDD, annual rows, diagnostics и
organizer version. `official-organizer-python` обозначает authority расчёта,
но не качество входной trajectory.

## Constraint и evaluation result

Violation содержит constraint name, kind, status, message, optional well,
observed value, limit и margin. Repair содержит date, well, before и after.
`feasible` означает отсутствие hard rejection; `validation_ready` дополнительно
требует отсутствия unknown/unconfigured validation constraint.

`RunResult` сохраняет baseline, optimized, `delta_chdd_m`,
`delta_chdd_percent`, top candidates, traces, provenance, artifact paths и
parse-back status. `delta_chdd_percent` считается только для positive baseline.

## Временные окна

`OptimizationScenario` имеет два окна:

- `optimization_horizon` — даты, на которых optimizer может менять controls;
- `evaluation_horizon` — даты для provider, validator и CHDD.

Evaluation horizon должен быть покрыт baseline schedule, а optimization horizon
должен находиться внутри evaluation horizon. Start inclusive, end exclusive.

До economics `TrajectoryValidator` отклоняет missing/duplicate/unknown или
out-of-horizon points, missing fields/metadata, non-finite/negative numbers и
unit mismatch. Monthly totals остаются explicit provider outputs.

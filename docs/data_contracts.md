# Контракты данных

## Входной schedule Model Z

| Keyword | Интерпретация проекта |
|---|---|
| `WELSPECS` | well id, group и grid `i/j` location |
| `DATES` | effective schedule date |
| `WCONPROD` | producer status, control mode и liquid target |
| `WCONINJE` | injector status и water injection target |
| `WELOPEN` | явное состояние `shut` |

Parser поддерживает только этот subset. Остальная deck physics остаётся в
неизменённом organizer original.

## Same-date commands

Parser сохраняет каждую поддерживаемую команду в `command_events` с
`sequence_index`, keyword и control. Для одной пары date/well последняя команда
становится effective control в `ControlSchedule`, а предыдущие получают
`overwritten_by_later_same_date_command = true`. Это сохраняет, в частности,
аудит `SHUT`, который иначе потерялся бы при обычном словарном overwrite.

Это ограниченное правило порядка для поддерживаемого subset, а не полная
модель Eclipse command semantics.

## `TrajectoryPoint`

| Поле | Значение | Экономическое использование |
|---|---|---|
| `wlpr` | liquid production rate | official `WLPR` и rate validation |
| `womr` | oil production rate | official `WOMR` |
| `wwir` | water injection rate | official `WWIR` |
| `bhp`, `thp` | bottom-hole/tubing-head pressure | diagnostics и будущие configured constraints |
| `monthly_liquid` | явный monthly liquid total | `WLPT_Diff` |
| `monthly_oil` | явный monthly oil total | `WOMT_Diff` |
| `monthly_injection` | явный monthly injection total | `WWIT_Diff` |
| `weff` | operating efficiency | official `WEFF` |

Проверенные единицы boundary: `wlpr` и `wwir` — cubic meters per day;
`womr` — organizer-compatible oil-rate unit; monthly fields — totals,
совместимые с `*_Diff` CHDD. `bhp` и `thp` должны иметь provider-declared
pressure units; проект пока не объявляет organizer validation unit.

CHDD adapter не выводит monthly totals из rates: provider должен передать их
явно.

## Official CHDD boundary

Adapter передаёт organizer implementation следующие поля:

```text
DATA, well, WLPT, WLPR, WOMT, WOMR, WWIR, WWIT,
THP, BHP, WEFF, WLPT_Diff, WOMT_Diff, WWIT_Diff
```

`OfficialChddAdapter` возвращает total CHDD, annual rows, diagnostics и
organizer version. `official-organizer-python` обозначает authority расчёта,
но не качество входной trajectory.

## Constraint result

Каждый violation содержит constraint name, kind, status, message, optional
well, observed value, limit и margin. Каждая repair содержит date, well, before
и after. `feasible` означает отсутствие hard rejection;
`validation_ready` дополнительно требует отсутствия unknown/unconfigured
validation constraint.

## Candidate evaluation и report

Evaluation содержит provider trajectory, official CHDD, feasibility, hard
violations, visible repairs, risk/OOD/trust diagnostics, risk-adjusted score,
economic status и failure text. `RunResult` сохраняет baseline, optimized,
`delta_chdd_m`, `delta_chdd_percent`, top candidates, traces, provenance,
artifact paths и parse-back status.

## Generated schedule

`outputs/` содержит provisional generated files. Они помечены provenance и не
являются organizer-validation-ready. Нельзя переименовывать synthetic/mock
schedule в final schedule без verified Model Z execution.

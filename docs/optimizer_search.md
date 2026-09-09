# Контракт optimizer и SearchPlan

## Исполнимость SearchPlan

Обычная validation проверяет JSON и identifiers. Дополнительная
`assess_search_plan_executability` отвечает, есть ли у плана хотя бы одна
поддерживаемая local candidate family для mutable well. Например,
producer-regional event без `producer_regional_factors` может быть валидным
intent, но неисполняемым планом.

`optimize_scenario` сохраняет исходный compiled plan и MAS provenance. Для
неисполняемого плана применяется один deterministic `rate_plateau_change`
fallback с сохранением selected wells, если это возможно. Второй LLM-call не
делается. Оба плана, причина и typed diagnostic записываются в report и trace.

## Исторические priors

`HistoricalSearchPriors` строится по поддерживаемому виду
`Model_Z_sch.inc`:

```powershell
python experiments/analyze_model_z_control_history.py
```

Период начинается `2007-01-01` и заканчивается `2025-08-01`: 224 monthly
steps, 103 wells, producer changes `5/10/15`, injector changes `5/10/15/20/25`.
В полном same-mode audit 31 197 пар: 30 788 unchanged и 409 changed.

Это search evidence only. Наблюдения не ограничивают rates, well modes,
physics или CHDD validation и не превращаются в hard constraints.

## Профили

По умолчанию используется `normal`. Deltas — magnitudes; generator предлагает
оба знака, если итоговый rate допустим.

| Профиль | Producer deltas | Injector deltas |
|---|---|---|
| `conservative` | `+/-5` | `+/-5, +/-10` |
| `normal` | `+/-5, +/-10` | `+/-5, +/-10, +/-15, +/-20` |
| `wide` | `+/-5, +/-10` | `+/-5, +/-10, +/-15, +/-20, +/-25` |

Профили и custom delta lists задаются scenario. Legacy `rate_step` сохраняется
и учитывается в ordering, если входит в выбранный профиль.

Technical feasibility владеет `ConstraintEngine`; official economic scoring
владеет `OfficialChddAdapter`.

## Production admission policy

The production numerical path applies a deterministic coverage-first admission
order when the bounded cap permits it: STOP, RATE DOWN, and RATE UP are kept
visible before repeating a single action family. The policy only reorders
already generated actions; it does not widen rate bounds, change constraints,
or select the final schedule. Diagnostics expose requested/admitted coverage
families and the admission strategy. Balanced pair/triplet composition remains
experimental and is physical-verification gated.

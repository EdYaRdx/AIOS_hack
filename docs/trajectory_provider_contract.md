# Контракт `TrajectoryProvider`

## Статус

Контракт frozen для интеграции заменяемых providers. Optimizer и evaluator
зависят от этого project-owned boundary, а не от архитектуры конкретной ML
модели.

```text
predict(state: FieldState, schedule: ControlSchedule) -> Trajectory
status() -> SimulatorStatus
```

ML framework types, tensors, modules, optimizer state, dataloaders и checkpoint
internals через boundary не передаются. Provider не становится CHDD authority.

## Вход

- `FieldState` — initial/current state сценария;
- `ControlSchedule` — candidate controls после deterministic constraint repair.

Provider может использовать собственные normalization и feature construction;
это не часть runtime contract.

## Обязательный output

`Trajectory` содержит sorted unique `(date, well_id)`. Каждый
`TrajectoryPoint` заполняет `date`, `well_id`, `mode`, `wlpr`, `womr`, `wwir`,
`bhp`, `thp`, `monthly_liquid`, `monthly_oil`, `monthly_injection`, `weff`.

Единицы:

- `wlpr`, `wwir`: `m3/day`;
- `womr`: organizer-compatible oil-rate unit;
- monthly fields: explicit totals, совместимые с CHDD `*_Diff`;
- `bhp`, `thp`: provider-declared pressure units.

Нельзя молча считать monthly totals как rate, умноженный на число дней.

## Provenance и версии

`Trajectory.provenance` — одно из `verified_high_fidelity`, `predicted`,
`synthetic_mock`, `organizer`. Только `verified_high_fidelity` допускает
high-fidelity claim.

Metadata обязан содержать `provider_version`, `model_version` и
`dataset_version`; при наличии добавляются feature/target schema, checkpoint,
dataset/split hashes, training/source commit, seed, device, units,
uncertainty/OOD и horizon metadata.

Текущий `team_surrogate` сообщает artifact id как model version, dataset
version, checkpoint/dataset/split hashes, fidelity, device и units.

## Typed failures

Используются project-owned ошибки `ProviderUnavailableError`,
`ProviderSchemaError`, `ProviderUnsupportedHorizonError`,
`ProviderOodRefusalError`, `ProviderPredictionError` и
`HighFidelityUnavailableError`, а также surrogate-specific
`SURROGATE_ARTIFACT_UNAVAILABLE`, `SURROGATE_RUNTIME_UNAVAILABLE` и
`SURROGATE_ARTIFACT_SCHEMA_INVALID`.

Missing/incompatible artifact fail-closed: автоматического fallback на
known-stub или synthetic нет.

## Реализации

- `known_stub` — exact predefined trajectory lookup;
- `synthetic_mock` — deterministic development mock;
- `team_surrogate` — provisional WellST artifact;
- `model_z` — fail-closed high-fidelity placeholder.

Первые два provider не являются Model Z physics. `team_surrogate` также не
является organizer-verified high-fidelity source.

## Validation boundary

Каждый provider result проходит `TrajectoryValidator` до
`OfficialChddAdapter`. Validator проверяет exact date/well coverage, fields,
finite values, non-negative values, units, provenance и metadata. При ошибке
создаётся failed candidate с typed `failure_type`, а CHDD не вызывается.

Historical chronology, 98.69% zero same-mode changes, historical ranges и
sparse conversions — priors для будущего поиска, не constraints.

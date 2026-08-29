# Контракт `TrajectoryProvider`

Статус: frozen integration contract Phase 1.

```text
predict(state: FieldState, schedule: ControlSchedule) -> Trajectory
status() -> SimulatorStatus
```

Optimizer и evaluator зависят от этого project-owned boundary, а не от
архитектуры ML-модели. Через него нельзя отдавать tensors, modules, optimizer
state, dataloaders или checkpoint internals.

## Вход

- `FieldState` — initial/current state сценария.
- `ControlSchedule` — candidate controls после deterministic constraint repair.

Provider может использовать собственную normalization и feature construction;
это не часть runtime contract.

## Обязательный output

`Trajectory` должен содержать отсортированные уникальные `(date, well_id)`.
Каждый `TrajectoryPoint` заполняет:

`date`, `well_id`, `mode`, `wlpr`, `womr`, `wwir`, `bhp`, `thp`,
`monthly_liquid`, `monthly_oil`, `monthly_injection`, `weff`.

Единицы:

- `wlpr`, `wwir`: m3/day;
- `womr`: единица oil rate, совместимая с official CHDD;
- `monthly_liquid`, `monthly_oil`, `monthly_injection`: явные monthly totals,
  совместимые с CHDD `*_Diff`;
- `bhp`, `thp`: единицы давления, объявленные provider.

Нельзя молча считать monthly totals как rate умножить на число дней.

## Provenance и версии

`Trajectory.provenance` обязан быть одним из:

- `verified_high_fidelity`;
- `predicted`;
- `synthetic_mock`;
- `organizer`.

Только `verified_high_fidelity` допускает high-fidelity Model Z claim. Каждый
provider обязан указать metadata:

- `provider_version`;
- `model_version`;
- `dataset_version`.

Для stub/mock разрешены значения `not_applicable_*`.

## Необязательные risk/OOD metadata

При наличии provider может передать `feature_schema_version`,
`ensemble_disagreement`, `ood_score`, `ood_threshold`,
`trust_region_distance`, `is_ood`, `warnings`. Risk penalties остаются
uncalibrated до появления verified Model Z labels.

## Typed failures

Используются ошибки из `aios_track2.simulator.base`:

- `ProviderUnavailableError`;
- `ProviderSchemaError`;
- `ProviderUnsupportedHorizonError`;
- `ProviderOodRefusalError`;
- `ProviderPredictionError`;
- `HighFidelityUnavailableError`.

Core evaluator превращает provider failure в failed candidate evaluation там,
где это разрешено runtime policy.

## Реализации текущей версии

- `known_stub`: exact predefined trajectory lookup; reservoir physics нет.
- `synthetic_mock`: deterministic mock для demo/test; это не Model Z physics.
- `surrogate`: factory path есть, но provider unavailable без teammate model.
- `model_z`: fail-closed, пока unchanged authoritative execution недоступен.

## Приоры не являются constraints

Monthly chronology, 98.69 percent zero same-mode changes, historical ranges и
sparse conversions — evidence для будущего поиска. Они не должны молча
становиться hard validation constraints.

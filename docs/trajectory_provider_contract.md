# TrajectoryProvider Contract

Status: Phase 1 frozen integration contract.

The core system depends on a model-free provider boundary:

```text
predict(state: FieldState, schedule: ControlSchedule) -> Trajectory
status() -> SimulatorStatus
```

Provider implementations must not expose ML-framework tensors, modules, optimizer state, training dataloaders, or checkpoint internals through this boundary.

## Inputs

- `FieldState`: scenario initial/current state.
- `ControlSchedule`: candidate controls after deterministic constraint repair.

The provider may maintain its own internal normalization and model-specific feature construction. Those internals are not part of the core runtime contract.

## Required Output

Return a `Trajectory` with sorted, unique `(date, well_id)` points.

Each `TrajectoryPoint` must populate:

- `date`
- `well_id`
- `mode`
- `wlpr`
- `womr`
- `wwir`
- `bhp`
- `thp`
- `monthly_liquid`
- `monthly_oil`
- `monthly_injection`
- `weff`

Required units:

- `wlpr`, `wwir`: cubic meters per day.
- `womr`: organizer-compatible oil-rate unit used by official CHDD inputs.
- `monthly_liquid`, `monthly_oil`, `monthly_injection`: explicit monthly totals compatible with official CHDD `*_Diff` columns.
- `bhp`, `thp`: provider-declared pressure units; used for diagnostics/future constraints until organizer validation units are frozen.

The CHDD adapter does not infer monthly totals from rates. Providers must supply monthly totals explicitly.

## Provenance

`Trajectory.provenance` must be one of:

- `verified_high_fidelity`
- `predicted`
- `synthetic_mock`
- `organizer`

Only `verified_high_fidelity` may support high-fidelity Model Z claims. Phase 1 known-stub and synthetic providers are `synthetic_mock`.

## Required Metadata

Every provider trajectory must include:

- `provider_version`
- `model_version`
- `dataset_version`

Use `not_applicable_*` values for deterministic stubs/mocks where appropriate.

## Optional Metadata

When available, use these keys:

- `feature_schema_version`
- `ensemble_disagreement`
- `ood_score`
- `ood_threshold`
- `trust_region_distance`
- `is_ood`
- `warnings`

Risk penalties remain uncalibrated until verified Model Z labels exist.

## Typed Failures

Providers should raise typed failures from `aios_track2.simulator.base`:

- `ProviderUnavailableError`
- `ProviderSchemaError`
- `ProviderUnsupportedHorizonError`
- `ProviderOodRefusalError`
- `ProviderPredictionError`
- `HighFidelityUnavailableError`

The core evaluator converts provider failures into failed candidate evaluations where appropriate.

## Phase 1 Providers

- `known_stub`: exact predefined trajectory lookup; no reservoir physics.
- `synthetic_mock`: deterministic mock demo provider; not Model Z physics.
- `surrogate`: unavailable until teammate adapter is provided.
- `model_z`: fail-closed while authoritative unchanged Model Z execution is unavailable.

## Future Priors Are Not Constraints

Research findings such as monthly chronology, 98.69 percent zero same-mode rate changes, historical producer/injector ranges, and sparse conversions are future optimizer priors only. They must not silently become hard constraints.

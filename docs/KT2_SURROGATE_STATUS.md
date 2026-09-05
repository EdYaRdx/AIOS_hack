# KT2 — текущий surrogate

Дата актуализации: 2026-09-05.

## Текущий champion

```text
artifact_id           = wellst-v1-ec95df7f7c95
architecture          = WellST-v1
dataset_version       = model-z-opm-reconciled-plus-pilot-20260902-unique01-04
fidelity              = provisional_pretrain
seed                  = 42
feature_schema        = model-z-runtime-features-with-physical-v1
target_schema         = aios.track2.trajectory-targets.v1
checkpoint_sha256     = ec95df7f7c9564f1b72623d45f2f15f58a8200428140355e7e1d168dcc05d444
dataset_manifest_hash = 244407d846cc90b5430feb57eaeabce7369d0b4031b55b9bc95a6921b81b7ffa
split_manifest_hash   = eb6c8be98c8807470de2fa4a47e557462408476b4862a709aafc1f3b9e01348c
feature_schema_hash   = ba238db251f8f8dee864d736f895b0876321116498c897f94f3482c24000a302
well_inventory_hash   = 6e506d7fdf84339d3635ba6405e03fe43d39602f987ce043b1a74e282cf2c2fc
model_config_hash     = 6d6d8d8dee5ff87b8abbdaba20ae46091998c53c787119cb023fc24bcdc7c503
normalization_hash    = e271376be22dc2b9ba7555936b5af16a183d11f1bec593f47810bcd4a9e9fdb4
```

Artifact находится локально в ignored path:
`artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/`.
Weights не входят в Git и не копируются в Docker image. Предыдущий artifact
`wellst-v1-48c39a794613` сохранён как ignored rollback reference.

Artifact provenance: upstream repository
`https://github.com/alexeikrivilev-cyber/AIOSHack`, commit
`9ce494522ea4c1b325d4f5ff0f5abdb40f9d905b` на 2026-08-31; training/product
provenance, указанная в artifact manifest, — commit
`47819bea3b61fa772cbc9886ec5afaf494b8954d`. Эти значения описывают источник
artifact и не являются текущим commit этого repository.

## Runtime contract

```text
static features  = 17
initial features = 8
control features = 7
targets          = 8
```

Initial feature order: `is_producer,is_injector,is_shut,wlpr,womr,wwir,bhp,thp`.
Control order: `target_rate,is_producer,is_injector,is_shut,delta_target_rate,mode_changed,time_since_change_months`.
Target order: `wlpr,womr,wwir,bhp,thp,monthly_liquid,monthly_oil,monthly_injection`.

Runtime передаёт project-owned `FieldState` и `ControlSchedule`, получает
project-owned `Trajectory`. Tensors, checkpoint objects и ML framework types
через boundary не проходят. Rates — `m3/day`, pressure units объявляет
provider, monthly fields — explicit totals для CHDD.

## Artifact evidence

Из `metrics.json` доступны следующие значения:

```text
scenario_count        = 2
best_epoch            = 92
best_validation_loss  = 420.8995
field aggregate MAE   = injection 1162.065516, liquid 928.307160, oil 553.482612
final cumulative MAE  = injection 5864.826932, liquid 2877.266978, oil 2122.272452
```

Per-target MAE: `wlpr=2.528555`, `womr=1.494583`, `wwir=7.584164`,
`bhp=30.851624`, `thp=24.077489`, `monthly_liquid=33.184040`,
`monthly_oil=28.540523`, `monthly_injection=39.024178`.

Metrics не различают train/development/test split, поэтому не формируется
generalization claim. Blind set не открывался и не использовался для selection.
`PROVISIONAL_MODEL_TRAINED=true`, `FINAL_SURROGATE_READY=false`,
`ORGANIZER_HIGH_FIDELITY_VERIFIED=false`.

## Initial state

Для текущей campaign используется reconciled state:

```text
initial_state_id = initial-state-2007-01-01-wellst-v1-ec95df7f7c95
date             = 2007-01-01
wells            = 103
state_sha256     = 3e6670d81cc99b36951f9e9244dd2f09d79badac9f3c77bed5b110c2157173ba
provenance       = provisional_strict_opm
```

Это не старый `demo_default`, но и не organizer-native verified dynamic state.
Initial-state contract описан в [data_contracts.md](data_contracts.md) и
[trajectory_provider_contract.md](trajectory_provider_contract.md).

## Integration evidence

Проведены direct inference, full horizon (103 wells x 224 monthly steps =
23,072 points), trajectory validation, known post-provider constraints,
Official CHDD, schedule generation и supported-subset parse-back. API/UI и
Docker read-only mount также проверялись. Эти результаты подтверждают
техническую интеграцию provider, а не Model Z parity или submission NPV.

Старые значения вроде `8.642815 -> 9.246284` относятся к предыдущему
integration context и сохранены только как historical evidence в старых
документах; текущая physical reference — strict-OPM baseline
`11773.948156824054`.

## Promotion rule

Текущий artifact остаётся champion до vNext с schema compatibility,
split-labelled development, independent acquired evaluation, product-path
compatibility и bounded strict-OPM evidence. Одна MAE или lower training loss
не являются достаточными для promotion.

Требования и machine-readable hard-negative evidence: [SURROGATE_TEAM_START_HERE](SURROGATE_TEAM_START_HERE.md)
и [`experiments/surrogate_handoff/phase9_campaign_01/`](../experiments/surrogate_handoff/phase9_campaign_01/).

Для нового artifact используйте [runbook приёма vNext](VNEXT_INTEGRATION_RUNBOOK.md):
acceptance выполняет identity/schema/full-horizon/benchmark checks, не копирует
weights и не заменяет текущий champion без physical verification.

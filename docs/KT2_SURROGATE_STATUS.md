# Статус surrogate для KT2

Дата обновления: 2026-09-02.

## Source repository

```text
repository = https://github.com/alexeikrivilev-cyber/AIOSHack
branch     = main
commit     = 9ce494522ea4c1b325d4f5ff0f5abdb40f9d905b
date       = 2026-08-31
```

Проверены актуальные `training/wellst.py`, `training/pipeline.py` и
`training/artifact_provider.py`. В current product перенесены только нужные
inference semantics; старый bundled product из upstream не копировался.

## Current artifact

```text
artifact_id           = wellst-v1-ec95df7f7c95
architecture          = WellST-v1
dataset_version       = model-z-opm-reconciled-plus-pilot-20260902-unique01-04
fidelity               = provisional_pretrain
seed                   = 42
feature_schema         = model-z-runtime-features-with-physical-v1
target_schema          = aios.track2.trajectory-targets.v1
checkpoint_sha256      = ec95df7f7c9564f1b72623d45f2f15f58a8200428140355e7e1d168dcc05d444
dataset_manifest_hash  = 244407d846cc90b5430feb57eaeabce7369d0b4031b55b9bc95a6921b81b7ffa
split_manifest_hash    = eb6c8be98c8807470de2fa4a47e557462408476b4862a709aafc1f3b9e01348c
```

Артефакт извлечён локально в ignored path
`artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/`.
ZIP и вес `model_state_dict.pt` не добавляются в Git. Предыдущий artifact
`wellst-v1-48c39a794613` сохранён в
`artifacts/team_surrogate/model_z_opm_densityfix_wellst_seed42_artifact/` для
rollback.

## Статус обучения

```text
PROVISIONAL_MODEL_TRAINED = true
FINAL_SURROGATE_READY = false
ORGANIZER_HIGH_FIDELITY_VERIFIED = false
```

Artifact содержит `scenario_count=2`, `best_epoch=92` и
`best_validation_loss=420.8995`. Конфигурация: 103 wells, 17 static features,
8 initial features, 7 control features, 8 targets и `prediction_mode=absolute`.
Metrics-файл содержит aggregate и cumulative
ошибки, но не маркирует их как train или development split. Поэтому train и
held-out claims не выдумываются.

Доступные фактические значения из artifact:

```text
field aggregate MAE: injection=1162.065516, liquid=928.307160, oil=553.482612
final cumulative MAE: injection=5864.826932, liquid=2877.266978, oil=2122.272452
```

Per-target MAE из `metrics.json`: `wlpr=2.528555`, `womr=1.494583`,
`wwir=7.584164`, `bhp=30.851624`, `thp=24.077489`,
`monthly_liquid=33.184040`, `monthly_oil=28.540523`,
`monthly_injection=39.024178`. Metrics не маркируют train/development/test
split, поэтому это evidence из artifact, а не generalization claim.

Защищённый blind set не открывался и не использовался для model selection.

## Архитектура

Текущий WellST состоит из:

```text
static-well encoder
initial-state encoder
control encoder
learned well embedding
        -> fusion
        -> GRU
        -> set/global context
        -> GRU
        -> trajectory output head
```

Проверенная конфигурация нового artifact: 103 wells, 17 static features,
8 initial features, 7 control features и 8 target features. Расширенные
physical/static признаки приходят из `runtime_context.npz` и не протекают в
optimizer, MAS или domain core.

## Входы и выходы

Runtime передаёт в backend `FieldState` и `ControlSchedule`. Artifact использует
well inventory, static `i/j` и completion/physical features, initial mode/rate/pressure features и controls
`target_rate`, mode flags, delta, mode-change flag и time-since-change.

Provider возвращает trajectory с targets:

```text
wlpr, womr, wwir, bhp, thp,
monthly_liquid, monthly_oil, monthly_injection
```

Rates объявляются в `m3/day`, pressures — в provider-declared `bar`, monthly
поля — explicit totals для CHDD. Structural masks обнуляют несовместимые
producer/injector/shut outputs. WOMR сохраняет ограничение текущего
organizer-compatible contract и не используется для заявления о полной
Model Z unit parity.

## Product system-test

Проверены:

- загрузка и hash validation artifact;
- direct CPU inference на 103 wells и 4 monthly steps;
- finite outputs и structural mode masks;
- `TrajectoryValidator`;
- CandidateEvaluator и `OfficialChddAdapter`;
- baseline/optimized ranking;
- provenance и artifact metadata в report;
- `wells_schedule.inc` и parser parse-back;
- API/UI offline run;
- Docker build/runtime с read-only artifact mount.

Direct inference дал `412/412` points для 4-month window. Full-horizon acceptance
дал `23,072/23,072` points для 103 wells × 224 months, успешный CHDD, schedule и
supported-subset parse-back. MAS OFF на canonical 4-month scenario дал baseline
`8.642815`, optimized `9.246284`, delta `+0.603469`. MAS ON прошёл после одной
transient structured-output failure на Injection Planner: baseline `8.642815`,
optimized `8.643420`, delta `+0.000605`. NPV values являются integration
evidence для provisional artifact.

## Fidelity и ограничения

`team_surrogate` — predicted/provisional provider. Это не unchanged Model Z
simulator и не organizer high-fidelity validation. Artifact не содержит real
dynamic initial state: runtime использует `schedule_modes` / `demo_default` с
`dynamic_values_available=false`. OPM replay, organizer trajectory labels,
split-labelled development/test metrics, WOMR/WOMT parity и final submission NPV
остаются неподтверждёнными.

## Promotion decision

Новый artifact промотирован в `current provisional`: manifest/config/context/hash,
direct inference, full horizon, MAS OFF, MAS ON, API/UI, experiment runner и
Docker acceptance прошли. Recorded target MAE лучше старого artifact по всем
восьми targets при сопоставимой full-horizon стабильности. Старый artifact не
удалён и остаётся rollback reference. Это не означает
`HIGH_FIDELITY_MODEL_Z_VERIFIED`.

Official CHDD считает экономику отдельно и остаётся единственным economic
authority. Neural model не выдаёт NPV напрямую.

## Текущая программа улучшений

Upstream strategy data-centric: больше независимых Model Z scenarios,
physical/static features, shared physical backbone, Model Z specialization,
active learning и HF calibration. Следующие эксперименты должны сравнивать
MAS OFF/ON на фиксированных artifact, seed, horizon, budget и CHDD config.

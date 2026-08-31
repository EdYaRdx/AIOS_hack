# Статус surrogate для KT2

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

## Artifact

```text
artifact_id           = wellst-v1-48c39a794613
architecture          = WellST-v1
dataset_version       = model-z-opm-provisional-densityfix
fidelity               = provisional_pretrain
seed                   = 42
feature_schema         = model-z-runtime-features-v1
target_schema          = aios.track2.trajectory-targets.v1
checkpoint_sha256      = 48c39a7946138cab9d83477d68e1752704e4ba727b1269fefe7d260fd0501a32
dataset_manifest_hash  = 10d1b268f20d143b9a6f37a7136c220d79e7b7369ee03cd078ae003ce4226c00
split_manifest_hash    = 4514c4a014e6467f56da0cf96aa7bc900c933fe7c43143fc72c56e88fc67a08d
```

Артефакт извлечён локально в ignored path
`artifacts/team_surrogate/model_z_opm_densityfix_wellst_seed42_artifact/`.
Вес `model_state_dict.pt` и ZIP не добавляются в Git.

## Статус обучения

```text
PROVISIONAL_MODEL_TRAINED = true
FINAL_SURROGATE_READY = false
ORGANIZER_HIGH_FIDELITY_VERIFIED = false
```

Artifact содержит `scenario_count=2`, `best_epoch=118` и
`best_validation_loss=1769.6783`. Metrics-файл содержит aggregate и cumulative
ошибки, но не маркирует их как train или development split. Поэтому train и
held-out claims не выдумываются.

Доступные фактические значения из artifact:

```text
field aggregate MAE: injection=1311.735004, liquid=992.189025, oil=2304.419152
final cumulative MAE: injection=12087.818578, liquid=8474.223639, oil=7748.091858
```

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

Проверенная конфигурация: 103 wells, 2 static features, 8 initial features,
7 control features и 8 target features.

## Входы и выходы

Runtime передаёт в backend `FieldState` и `ControlSchedule`. Artifact использует
well inventory, static `i/j`, initial mode/rate/pressure features и controls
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
- API/UI offline run.

MAS-OFF provisional run дал baseline `26.27111324503103`, optimized
`26.793632537225776`, delta `+0.5225192921947439`.

## Fidelity и ограничения

`team_surrogate` — predicted/provisional provider. Это не unchanged Model Z
simulator и не organizer high-fidelity validation. OPM replay, organizer
trajectory labels, labelled development metrics, WOMR/WOMT parity и final
submission NPV остаются неподтверждёнными.

Official CHDD считает экономику отдельно и остаётся единственным economic
authority. Neural model не выдаёт NPV напрямую.

## Текущая программа улучшений

Upstream strategy data-centric: больше независимых Model Z scenarios,
physical/static features, shared physical backbone, Model Z specialization,
active learning и HF calibration. Следующие эксперименты должны сравнивать
MAS OFF/ON на фиксированных artifact, seed, horizon, budget и CHDD config.

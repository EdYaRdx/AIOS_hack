# Контракт интеграции surrogate

## Runtime boundary

`TeamSurrogateTrajectoryProvider` принимает project-owned `FieldState` и
`ControlSchedule`, а возвращает project-owned `Trajectory`. Tensors, checkpoint
objects, framework types и model-specific classes наружу не выходят.

Surrogate предсказывает trajectory, но не NPV и не финальный schedule. Optimizer
создаёт candidates, `ConstraintEngine` владеет control feasibility,
`TrajectoryValidator` проверяет структуру/provenance, отдельный
`TrajectoryConstraintEngine` проверяет известные ограничения trajectory, а
`OfficialChddAdapter` считает экономику.

## Artifact contract

В artifact directory ожидаются:

```text
manifest.json
metrics.json
model_config.json
model_state_dict.pt
normalization.json
runtime_context.json
runtime_context.npz
```

Adapter проверяет manifest, canonical JSON hashes, checkpoint hash, runtime
context, feature-schema consistency, dimensions, target order и 103-well
inventory. New WellST artifact может содержать `prediction_mode=absolute` и
default `baseline_*` checkpoint metadata; backend принимает их только при
подтверждённом `absolute` и `baseline_configured=false`. Unknown entries или
configured baseline дают typed fail-closed error. Silent fallback на
stub/synthetic запрещён.

Обязательные targets:

```text
wlpr, womr, wwir, bhp, thp,
monthly_liquid, monthly_oil, monthly_injection
```

Runtime rates имеют `m3/day`, pressure fields - provider-declared units,
monthly fields - explicit totals. Это поддержанный subset contract, а не заявление
о полной Eclipse semantics.

## Provenance и initial state

Trajectory и RunReport сохраняют artifact id, architecture, dataset/model version,
fidelity, feature/target schema, hashes, commit, seed, device, units и optional
uncertainty/OOD metadata. `provisional_pretrain` не означает organizer validation.

`FieldState.metadata` содержит `aios.track2.initial-state.v1`, date, source,
fidelity, feature schema, units, well ordering/hash, state hash и
`dynamic_values_available`. `schedule_modes` с `demo_default` - только demo
initial state; он не выдаётся за verified dynamic Model Z observation. Provider
должен fail-closed, если новый artifact требует отсутствующие признаки.

## Physical calibration boundary

The current 15-candidate physical corpus is sufficient for acquisition
diagnostics, not for surrogate promotion. EC95 is not a sole selector, and
challenger artifacts are same-candidate committee voters only. Committee
aggregation uses within-model rank, delta sign, and agreement; absolute CHDD
is not averaged across model families. The production trajectory provider and
Official CHDD authority remain unchanged until independent physical evidence
supports a promotion.

## Full-horizon smoke

```powershell
aios-track2 full-horizon --provider team_surrogate --output-root outputs/runs
```

Acceptance path проверяет 103 wells, 224 monthly steps, 23 072 expected points,
trajectory validation, known post-provider constraints, Official CHDD, artifact
creation и schedule parse-back. Локальный artifact остаётся provisional, пока не
появятся verified high-fidelity labels, reference NPV и реальное dynamic initial
state.

## Конфигурация

```json
{
  "provider": {
    "type": "team_surrogate",
    "settings": {
      "artifact_path": "artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42",
      "device": "auto"
    }
  }
}
```

Установка optional runtime: `python -m pip install -e ".[surrogate]"`. Canonical
artifact tracked в repository по пути `artifacts/team_surrogate/` и копируется в
Docker image; отдельный host mount или ручная загрузка project-specific файлов не
нужны. Проверка delivery contract выполняется командами
`aios-track2 artifacts status` и `aios-track2 artifacts verify`.

Текущий artifact технически совместим с provider contract и является
`current provisional`. Для campaign lane доступен reconciled dynamic initial
state `initial-state-2007-01-01-wellst-v1-ec95df7f7c95` с provenance
`provisional_strict_opm`; это не organizer-native verified state. Unchanged
Model Z parity, split-labelled blind/test evidence и high-fidelity verification
не подтверждены.

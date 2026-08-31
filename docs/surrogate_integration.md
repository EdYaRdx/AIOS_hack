# Контракт интеграции surrogate

## Граница

`TeamSurrogateTrajectoryProvider` — единственная product boundary для Phase 5
team artifact. На вход он получает существующие `FieldState` и
`ControlSchedule`, на выходе возвращает доменный `Trajectory`. Tensors,
checkpoint objects, framework types и model-specific classes наружу не выходят.

Surrogate предсказывает trajectory. Optimizer создаёт candidates,
`ConstraintEngine` владеет feasibility и repairs, `CandidateEvaluator` задаёт
evaluation flow, `OfficialChddAdapter` остаётся экономическим authority.

## Контракт artifact

В directory должны быть:

```text
manifest.json
metrics.json
model_config.json
model_state_dict.pt
normalization.json
runtime_context.json
runtime_context.npz
```

Adapter проверяет schema, canonical JSON hashes, checkpoint hash,
runtime-context hashes, dimensions, target order и 103-well inventory.
Отсутствующий или несовместимый artifact даёт typed fail-closed error; silent
fallback на stub или synthetic запрещён.

Обязательные targets:

```text
wlpr, womr, wwir, bhp, thp,
monthly_liquid, monthly_oil, monthly_injection
```

В runtime rates имеют `m3/day`, pressures — объявленные provider units, а
monthly fields передаются как explicit totals. Structural mode masks и
finite-value checks являются частью адаптера. Это supported subset, а не
заявление о полной Eclipse semantics.

## Provenance

Trajectory и RunReport сохраняют artifact id, architecture, dataset version,
fidelity, feature/target schemas, checkpoint/dataset/split hashes, commits,
seed, device, units, uncertainty/OOD availability и warnings. Текущий artifact
имеет fidelity `provisional_pretrain`; его metrics не доказывают organizer
validation.

## Конфигурация

```json
{
  "provider": {
    "type": "team_surrogate",
    "settings": {
      "artifact_path": "../artifacts/team_surrogate/model_z_opm_densityfix_wellst_seed42_artifact",
      "device": "auto"
    }
  }
}
```

Optional runtime dependency устанавливается командой
`python -m pip install -e ".[surrogate]"`. Artifact не tracked, не копируется
в Docker image и должен монтироваться туда read-only.

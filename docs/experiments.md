# Эксперименты и evidence

Экспериментальная инфраструктура фиксирует scenario, provider, seed, profile,
budget, MAS mode, provenance и выходы одного запуска. Synthetic/mock и predicted
trajectories не доказывают Model Z physics и не являются organizer-verified NPV.

## Lightweight runner

```powershell
aios-track2 experiment `
  --scenario configs/phase1.known_stub.json `
  --experiment-id smoke `
  --provider known_stub `
  --seed 42 `
  --budget 4 `
  --output-root outputs/experiments
```

Runner сохраняет:

```text
outputs/experiments/smoke/record.json
outputs/experiments/smoke/records.csv
```

`record.json` имеет схему `aios.track2.experiment-record.v1` и содержит:

- `experiment_id`, timestamp, product commit;
- artifact id/hash reference, scenario identity и config hash;
- provider, seed, profile, budget и MAS mode;
- baseline/optimized NPV, delta и uplift;
- generated/deduplicated candidates, control/trajectory rejects,
  unknown constraints, evaluated candidates и CHDD evaluations;
- runtime, candidate throughput, fidelity, validation state и schedule hash.

CSV экспортирует тот же record в машинно-читаемой форме. Timestamp является
provenance поля и не участвует в numerical input; для fixed seed/config должны
совпадать scenario/provider/NPV/count/hash fields.

## Текущие evidence

| ID | Статус | Evidence |
|---|---|---|
| EXP-001 | COMPLETED | Synthetic/graph research experiment; не Model Z evidence |
| CHDD-REG-001 | COMPLETED WITH LIMITATIONS | Official CHDD adapter tests |
| EXP-004 | PROVISIONAL | WellST adapter, trajectory validation, CHDD, schedule и parse-back |
| PHASE6-SMOKE | COMPLETED | Deterministic known_stub experiment record/export |
| PHASE6-FULL-HORIZON | COMPLETED | 103 wells × 224 months на synthetic и current team surrogate |
| EXP-002/003 | BLOCKED | Нет verified labels и unchanged high-fidelity simulator |

## Workflow следующего artifact

1. Положить artifact в ignored directory.
2. Проверить manifest, schema, hashes и initial-state contract.
3. Выполнить direct inference smoke и provider conformance tests.
4. Выполнить full-horizon smoke.
5. Сохранить fidelity, validation и provenance; отдельно replay top-K.
6. После надёжного evidence запустить MAS OFF/ON comparison и batch inference.
7. Только затем принимать решения о profile, budget и optimizer tuning.

Полная команда package и требования к clean delivery описаны в
[reproducibility.md](reproducibility.md). Полный experiment matrix и крупный
optimizer tuning не запускались: сначала нужны real initial state,
split-labelled metrics и high-fidelity evidence.

# Runbook: приём surrogate vNext

Этот runbook описывает product-side приём нового artifact. Он не обучает
модель, не меняет runtime contract и по умолчанию не запускает strict OPM.
Текущий artifact `wellst-v1-ec95df7f7c95` остаётся champion до явного решения.

## Что передать product-команде

Artifact должен быть отдельным каталогом со следующими файлами:

```text
manifest.json
metrics.json
model_config.json
model_state_dict.pt
normalization.json
runtime_context.json
runtime_context.npz
```

Manifest обязан содержать `artifact_id`, `architecture_id`, hashes
checkpoint/config/normalization/runtime context, dataset и split hashes,
feature/target schema, well inventory, seed, training commit и `fidelity`.
`metrics.json` должен разделять TRAIN, DEVELOPMENT/VALIDATION и INDEPENDENT
ACQUIRED EVALUATION. Blind set явно отмечается и не используется для selection.
Без split labels generalization claim не формируется.

Путь к artifact передаётся аргументом. Artifact не копируется в `outputs/`, не
перезаписывает ec95 и не добавляется в Git.

## Совместимость

Проверяется существующим `TeamSurrogateTrajectoryProvider`:

- WellST-compatible model и state dict;
- 103 well IDs и неизменный порядок inventory;
- static, initial-state, control и scenario feature groups;
- target order `wlpr,womr,wwir,bhp,thp,monthly_liquid,monthly_oil,monthly_injection`;
- units и normalization modes;
- `FieldState` от `2007-01-01` и полный control schedule;
- finite output и project-owned `Trajectory`, без ML-framework типов через
  boundary.

Поддержанные units и provenance определены в `TrajectoryProvider`; predicted
trajectory не становится physical truth.

## Одна команда

Из корня repository:

```powershell
\.venv\Scripts\aios-track2.exe surrogate-accept `
  --artifact-path artifacts\team_surrogate\<new-artifact>
```

Необязательные аргументы: `--scenario` для явного canonical config и
`--output-root` для другого локального каталога evidence. По умолчанию workflow
использует `experiments/campaign/configs/baseline_real_initial_state_v1.json`,
не требует Polza и не включает MAS. Stages:

1. manifest, required files и SHA-256 identity;
2. provider/schema compatibility и direct inference;
3. full horizon: 103 wells x 224 months = 23,072 points;
4. одинаковый product path с `OfficialChddAdapter` для narrow и wide-16;
5. frozen seeds `42`, `43`, `44` в narrow benchmark и seed `42` в wide-16;
6. hard-negative diagnostics для доступных Phase 9 schedules;
7. old-vs-new comparison с ec95 champion;
8. machine-readable gate и human-readable summary.

По умолчанию выполняются predicted benchmarks, но не strict OPM. Bounded
strict OPM разрешён только после software gate и отдельного решения команды.
Campaign #2 начинается только после успешной strict-OPM проверки.

## Output contract

```text
outputs/surrogate_acceptance/<artifact-id>/
  artifact_identity.json
  compatibility.json
  benchmark_results.jsonl
  hard_negative_results.jsonl
  comparison_vs_champion.json
  acceptance_report.json
  acceptance_summary.md
```

В каждом machine-readable evidence report сохраняются git SHA, artifact и
scenario identity/hash, initial-state hash, timestamp, provider, preset, seed,
budget, width, economic authority и fidelity. Weights в output не дублируются.

## Интерпретация gate

`acceptance_report.json` содержит flags:

```text
ARTIFACT_VALID
SCHEMA_COMPATIBLE
FULL_HORIZON_ACCEPTED
RUNTIME_ACCEPTABLE
BENCHMARK_EXECUTED
HARD_NEGATIVES_EXECUTED
RANKING_BETTER_OR_EQUAL
FALSE_POSITIVES_ACCEPTABLE
NO_MAJOR_REGRESSION
PHYSICAL_VERIFICATION_REQUIRED
```

`RANKING_BETTER_OR_EQUAL=true` говорит только о predicted comparison и не
переводит artifact в champion. При полном software evidence итог до physical
проверки остаётся `HOLD`. Невалидный artifact получает `REJECT`, неполный
запуск `INCONCLUSIVE`. Hard-negative results разделяются на historical
campaign evidence и independent evaluation; train-used case не считается
independent proof.

## Frozen benchmark и promotion

Сравниваются одинаковые scenario, initial state, CHDD config, seed, horizon и
presets:

| Preset | `max_selected_wells` | `max_discrete_candidates` |
|---|---:|---:|
| `benchmark_narrow` | 1 | 2 |
| `recommended_wide_16` | 2 | 16 |

`evaluation budget` и `search width` независимы. Изменение predicted CHDD,
одной MAE или training loss не является достаточным условием promotion.
Нужны schema compatibility, full horizon, split-labelled evidence, ranking и
false-positive checks, приемлемые runtime/throughput, затем bounded strict OPM.

После OPM/UI/package smoke обновите release decision отдельным commit. До
этого `WAIT_FOR_NEW_SURROGATE=true`, `CURRENT_SURROGATE_PROVISIONAL=true`.

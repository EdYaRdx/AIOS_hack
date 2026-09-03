# Требования к surrogate vNext

Текущий champion `wellst-v1-ec95df7f7c95` сохраняется до появления нового
artifact с независимым evidence. Следующая iteration должна адресовать
ошибочный optimistic ranking в injector STOP/rate и regional-control
counterfactuals, не расширяя product authority.

## Данные

Получить targeted strict-OPM labels для single-injector STOP, partial
reduction, increase, соседних rate magnitudes и соседних control dates. Добавить
regional injector и обоснованные sparse producer/injector cases. Baseline
identity должна быть одинаковой во всех источниках; HYP-002 нельзя использовать
до harmonization mismatch по wells `6` и `76`.

## Разделение

Отдельно пометить TRAIN/ACTIVE-LEARNING, INDEPENDENT ACQUIRED EVALUATION и
PROTECTED BLIND. Correlated campaign replays не считать независимыми доменами.
Blind set не открывать. Case, добавленный в train, исключить из независимого
evaluation claim.

## Artifact и provenance

Сохранить WellST-compatible package:

```text
manifest.json
metrics.json
model_config.json
model_state_dict.pt
normalization.json
runtime_context.json
runtime_context.npz
```

Обязательны artifact/architecture IDs, checkpoint SHA256, dataset manifest hash,
split hash, feature schema hash, well inventory hash, seed, training commit,
fidelity и training environment. Schema и initial-state order должны быть
совместимы с текущим `TrajectoryProvider` contract.

## Acceptance metrics

Отдельно сообщить per-target MAE, field aggregate MAE, final cumulative error,
early/product-horizon error, ranking quality, uplift sign accuracy,
false-positive rate, Top-K hit rate, rank correlation/top-K regret при наличии
выборки, runtime и candidates/sec. Injector hard-negative families обязательны.

Нельзя заявлять TEST или generalization, если соответствующего split нет.
Нельзя промотировать artifact по одной MAE или training loss.

## Return package

Передать directory path, manifest, metrics, split policy, hashes и краткий
comparison с champion. Product-side Phase 10 проверит artifact, direct/full
horizon inference, trajectory validation, Official CHDD, hard negatives,
малый MAS-OFF search и Docker/API/UI path. Только после этого принимается
решение о promotion.

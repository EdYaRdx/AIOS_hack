# Surrogate Team — START HERE

Дата: 2026-09-03. Это первая страница для команды, которая будет обучать
следующую версию surrogate. Все выводы ниже относятся к текущему
provisional artifact и локальному strict-OPM evidence; они не являются
organizer-authoritative high-fidelity claims.

## 1. Что строит продукт

AIOS Track 2 ищет управляющие воздействия на 103 скважины. Runtime принимает
`OptimizationScenario`, строит baseline и candidates, прогнозирует trajectory,
проверяет constraints и считает экономику. Выходом являются `RunResult`,
`run_report.json` и `wells_schedule.inc`.

## 2. Каноническая архитектура

```text
OptimizationScenario
  -> MAS / typed planning (если включён)
  -> SearchPlanCompiler
  -> sparse hierarchical optimizer
  -> ConstraintEngine
  -> TeamSurrogateTrajectoryProvider
  -> TrajectoryValidator
  -> trajectory constraints
  -> OfficialChddAdapter
  -> candidate ranking
  -> RunResult / wells_schedule.inc
```

Физическая confirmation lane:

```text
wells_schedule.inc -> audited compatibility working copy
  -> OPM Flow 2026.04 -> provisional trajectory export
  -> Official CHDD -> strict-OPM campaign evidence
```

## 3. Границы authority

- MAS/LLM выбирает bounded search scope и не задаёт final rates.
- Optimizer создаёт численные controls и `Candidate`.
- Constraint engines владеют feasibility и repairs.
- Surrogate предсказывает trajectory и не считает NPV.
- Strict OPM — текущая физическая replay-проверка, но не organizer HF truth.
- `OfficialChddAdapter`/Official CHDD — единственный economic authority.

Не изменяйте эти границы ради улучшения screening score.

## 4. Текущий artifact

```text
artifact_id          = wellst-v1-ec95df7f7c95
architecture         = WellST-v1
dataset_version      = model-z-opm-reconciled-plus-pilot-20260902-unique01-04
fidelity             = provisional_pretrain
seed                 = 42
checkpoint_sha256    = ec95df7f7c9564f1b72623d45f2f15f58a8200428140355e7e1d168dcc05d444
dataset_manifest_hash= 244407d846cc90b5430feb57eaeabce7369d0b4031b55b9bc95a6921b81b7ffa
split_manifest_hash  = eb6c8be98c8807470de2fa4a47e557462408476b4862a709aafc1f3b9e01348c
feature_schema       = model-z-runtime-features-with-physical-v1
```

Artifact не tracked. Локальный путь:
`artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/`.
Полный manifest и известные metrics находятся в
[`KT2_SURROGATE_STATUS.md`](KT2_SURROGATE_STATUS.md).

Runtime contract: 17 static features, 8 initial features, 7 control features,
8 targets. Текущий artifact также фиксирует feature schema hash
`ba238db251f8f8dee864d736f895b0876321116498c897f94f3482c24000a302`, well
inventory hash `6e506d7fdf84339d3635ba6405e03fe43d39602f987ce043b1a74e282cf2c2fc`,
model config hash `6d6d8d8dee5ff87b8abbdaba20ae46091998c53c787119cb023fc24bcdc7c503`
и normalization hash
`e271376be22dc2b9ba7555936b5af16a183d11f1bec593f47810bcd4a9e9fdb4`.

Доступные artifact metrics: field aggregate MAE injection `1162.065516`,
liquid `928.307160`, oil `553.482612`; final cumulative MAE injection
`5864.826932`, liquid `2877.266978`, oil `2122.272452`. Metrics не имеют
однозначной train/development/test маркировки, поэтому это не generalization
claim и не основание для promotion.

## 5. Initial state

Кампания использует отдельный reconciled initial state:

```text
id          = initial-state-2007-01-01-wellst-v1-ec95df7f7c95
date        = 2007-01-01
wells       = 103
sha256      = 3e6670d81cc99b36951f9e9244dd2f09d79badac9f3c77bed5b110c2157173ba
provenance  = provisional_strict_opm
```

Initial feature order: `is_producer,is_injector,is_shut,wlpr,womr,wwir,bhp,thp`.
Это сильнее старого `demo_default`, но не organizer-native verified HF truth.

## 6. Strict OPM validation

Локальная lane зафиксирована в
[`strict_opm_replay.md`](strict_opm_replay.md): strict-opm-flow `2026.04`,
Docker image digest
`sha256:18c497f6a918c160cd290081d4163abf6e2c349797e18e3b5669c9095044adff`,
pinned upstream pipeline commit
`1221e3cdfc40e02d3d8e601e22ce8a9ecb5e4eab`. Organizer schedule не изменяется:
создаётся audited working copy, в неё вводится schedule, затем экспортируются
trajectory и labels для Official CHDD.

OPM не предоставляет organizer-native `WOMR/WOMT` напрямую. Текущий
provisional path использует PVT/completion-weighted conversion, описанный в
strict-OPM документе. Поэтому fidelity остаётся `provisional_strict_opm`.

Команда для явно настроенного replay:

```powershell
.\.venv\Scripts\aios-track2.exe replay-opm `
  --schedule <path-to-wells_schedule.inc> `
  --pipeline upstream `
  --output outputs\campaign\replay.json
```

## 7. Текущий physical baseline

Канонический local strict-OPM baseline через Official CHDD:

```text
baseline_chdd_m = 11773.948156824054
```

Это текущая optimization reference. Старые значения `8.x`, `9.x`, `26.x` и
surrogate screening scores `5xxx` относятся к другим integration/screening
контекстам и не являются текущим physical baseline.

## 8. Что показала autonomous campaign

Кампания `codex-npv-campaign` закрыта. Один initial state, seed `42`, horizon
`2007-01-01` — `2025-08-01`, MAS OFF; рассмотрены HYP-002...HYP-010.

- 6 challenger candidates прошли strict-OPM replay;
- 3 cases остались screening-only;
- 0 strict-OPM improvements;
- incumbent не изменился;
- best surrogate screen: HYP-007, predicted `5280.50295254361`, strict OPM
  `11629.505352536962`, delta `-144.44280428709135`;
- latest durable registry pointer: HYP-010, не best score и не promotion;
- numerical plateau для текущего surrogate и исследованных search families:
  `true`.

Это не доказательство глобального optimum. Вывод только такой: после
повторного strict-OPM disagreement новый search tuning на том же surrogate не
является приоритетом по сравнению с targeted data и обучением vNext.

## 9. Где surrogate ошибается

Наблюдаемый сигнал: optimism в injector STOP/rate и regional injector
counterfactuals. Это небольшая correlated sample, не calibrated error law.

Semantic audit разделяет причины:

- HYP-004, HYP-005, HYP-008 имеют product schedule, эквивалентный baseline, и
  не replay-ились: статус `UNKNOWN_NOT_REPLAYED`, не false positive;
- шесть replayed challengers были distinct после OPM materialization и все
  получили strict CHDD ниже baseline;
- HYP-002 имеет baseline-source mismatch: в replay изменились wells `6` и
  `76`, хотя целевым был `76`;
- same-date overwrite в поддержанном parser subset не найден.

Различайте `MODEL_RANKING_ERROR`, `PRODUCT_OPM_SEMANTIC_COLLAPSE` и
`TRUE_PHYSICAL_NEGATIVE_RESPONSE`. Полная классификация находится в
`failure_modes.json` и `semantic_collapse_audit.json`.

## 10. Handoff package

Машиночитаемый пакет:
`experiments/surrogate_handoff/phase9_campaign_01/`.

В нём есть `manifest.json`, `campaign_candidates.jsonl`,
`strict_opm_replays.jsonl`, `failure_modes.json`,
`semantic_collapse_audit.json`, `split_recommendation.json`,
`targeted_data_request.json`, `next_surrogate_requirements.md` и
`next_surrogate_acceptance_contract.json`. Исходные campaign configs намеренно
не переносились в `main`; ветка `codex-npv-campaign` сохранена отдельно.

## 11. Запрос новых данных

Получите targeted strict-OPM cases вокруг disagreement:

- single-injector rate perturbations и STOP;
- partial reduction, increase и соседние rate magnitudes;
- соседние management dates;
- regional injector perturbations;
- sparse producer/injector combinations, если они физически обоснованы;
- controls рядом с campaign hard negatives.

Не добавляйте большой случайный batch без hypothesis. Цель — получить новые
independent physical labels там, где surrogate был optimistic.

## 12. Split policy

Campaign cases correlated и не равны шести независимым evaluation domains.

- `TRAIN / ACTIVE_LEARNING`: новые targeted cases только после фиксации их
  provenance и роли;
- `INDEPENDENT ACQUIRED EVALUATION`: новые OPM scenarios и часть hard-negative
  families, не использованные для обучения;
- `PROTECTED BLIND`: не трогать и не использовать для model selection.

Case, попавший в train, больше не может считаться independent proof.

## 13. Что вернуть как surrogate vNext

Ожидается новый artifact и companion evidence package:

```text
manifest.json
metrics.json
model_config.json
model_state_dict.pt
normalization.json
runtime_context.json
runtime_context.npz
```

Manifest обязан содержать artifact ID, architecture ID, checkpoint SHA256,
dataset/split hashes, feature schema hash, well inventory hash, seed, training
commit, fidelity и training environment. Metrics должны отдельно показывать
TRAIN, DEVELOPMENT/VALIDATION и ACQUIRED EVALUATION; TEST указывать только если
он действительно существует. Blind status обязателен.

## 14. Метрики acceptance

Сравнение с `wellst-v1-ec95df7f7c95` должно включать per-target MAE, field
aggregate MAE, final cumulative error, early/product-horizon error, candidate
ranking quality, predicted uplift sign accuracy, false-positive rate, Top-K hit
rate, rank correlation/top-K regret при достаточной выборке, runtime и
candidates/sec. Отдельно нужны результаты на injector STOP/rate/regional
hard-negative families.

Current champion не заменяется только из-за меньшего training loss или одной
улучшенной MAE. Нужны schema compatibility, split-labelled development,
independent acquired evaluation, product-path compatibility и bounded strict-OPM
evidence.

## 15. Ответственность команд и границы изменений

Product/system сторона владеет runtime, optimizer, MAS, constraints, Official
CHDD, strict-OPM integration, campaign ledger, Docker/UI и delivery.
Surrogate-команда владеет targeted OPM data acquisition, dataset construction,
split integrity, training, evaluation и artifact packaging/provenance.

Не меняйте для этой iteration numerical core, optimizer search policy, MAS
authority, `TrajectoryProvider` contract, Official CHDD, strict-OPM conversion,
organizer originals, protected blind set и текущий champion без отдельного
evidence-based решения.

## 16. Как вернуть artifact

Положите artifact в новую ignored directory, добавьте companion manifest,
metrics, split/provenance и hashes. Не добавляйте weights в Git. Передайте
product-команде путь к directory, artifact ID и SHA256, затем выполните:

```powershell
.\.venv\Scripts\aios-track2.exe status
.\.venv\Scripts\aios-track2.exe full-horizon `
  --provider team_surrogate `
  --output-root outputs\runs
.\.venv\Scripts\python.exe -m pytest -q
```

## 17. После возврата

Product-команда выполнит Phase 10 contract: manifest/hash validation, schema и
initial-state compatibility, direct inference, `TrajectoryValidator`, 103x224
full horizon, trajectory constraints, Official CHDD, hard-negative comparison,
old-vs-new evaluation, малый MAS-OFF search, Docker/API/UI smoke и promotion
decision. Только после promotion возможна autonomous NPV campaign #2.

До этого решения канонический статус: `WAIT_FOR_NEW_SURROGATE=true`.

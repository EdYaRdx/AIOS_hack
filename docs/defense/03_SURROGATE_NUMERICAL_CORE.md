# WellST surrogate и numerical search

## Коротко

WellST — screening surrogate для trajectory targets, не simulator и не источник authoritative NPV. Numerical optimizer — основной создатель candidate controls. Внешний LLM/agents ограничивают область поиска через typed intent, а Official CHDD оценивает экономику через сохранённый organizer implementation.

## WellST artifact

Canonical artifact: wellst-v1-ec95df7f7c95.

Manifest фиксирует fidelity=provisional_pretrain, blind_metrics=null, high_fidelity_top_k_status=not_run, seed 42, два сценария, 46 350 valid points и dataset version model-z-opm-reconciled-plus-pilot-20260902-unique01-04. В директории artifact нет split manifest, который позволил бы отнести приведённые метрики к независимому test/blind set.

### Конфигурация

| Параметр | Значение |
|---|---:|
| Well count | 103 |
| Static / initial / controls / targets | 17 / 8 / 7 / 8 |
| Well embedding | 24 |
| Static hidden / control hidden | 48 / 48 |
| Hidden dimension | 128 |
| GRU layers | 1 + 1 |
| Dropout | 0.05 |
| Mixer | set |
| Prediction mode | absolute |

### Forward path

Кодовый путь в src/aios_track2/surrogate/wellst_backend.py:

1. Static, initial-state и control encoders на каждую скважину плюс well-ID embedding.
2. Feature fusion.
3. Per-well GRU1 для временного отклика.
4. Masked cross-well mean pooling и context encoder.
5. Sigmoid gate смешивает well representation с межскважинным контекстом.
6. Per-well GRU2 и output head выдают trajectory targets.

Targets в точном contract order: WLPR, WOMR, WWIR, BHP, THP, monthly_liquid, monthly_oil, monthly_injection.

### Artifact metrics

Значения из metrics.json; MAE/RMSE/bias указаны в raw target units. Единицы и split semantics следует брать только из сопровождающего dataset contract; отдельного split manifest рядом нет.

| Target | MAE | RMSE | Bias |
|---|---:|---:|---:|
| BHP | 30.851624 | 43.272717 | 0.157065 |
| monthly_injection | 39.024178 | 112.720222 | 4.957013 |
| monthly_liquid | 33.184040 | 59.463691 | 4.253778 |
| monthly_oil | 28.540523 | 52.409107 | 3.549118 |
| THP | 24.077490 | 34.703589 | 2.770935 |
| WLPR | 2.528555 | 4.224727 | −1.491383 |
| WOMR | 1.494583 | 2.925848 | −0.605212 |
| WWIR | 7.584164 | 23.547817 | −6.875522 |

Прочие artifact aggregates: field_aggregate_mae — injection 1162.065516, liquid 928.307160, oil 553.482612; final_cumulative_mae — injection 5864.826932, liquid 2877.266978, oil 2122.272452. Это записанные метрики, не проценты accuracy. Они не заменяют physical replay.

Manifest training provenance: best epoch 92, best validation loss 420.8995, NVIDIA RTX 5070, CUDA 12.8, Python 3.12.10, torch 2.9.1+cu128. Это характеристики записанного training run, не hardware claim для deployment.

### Безопасная интерпретация

- Допустимо: «WellST используется для ускоренного trajectory screening».
- Допустимо: «Artifact provisional_pretrain; blind metrics отсутствуют».
- Нельзя: «high-fidelity surrogate», «test accuracy», «validated generalization».
- Нельзя объяснять высокий BHP MAE одним фактором без разбора target units, split и residuals.
- Физическая проверка и unit-aware constraint audit остаются отдельными gates.

## Numerical optimizer

### Основной путь

SearchPlanCompiler превращает typed role intents в ограниченный SearchPlan. Основной обычный search path — HierarchicalCandidateGenerator с BeamSearchOptimizer, sparse candidate generation, deduplication и ограниченным budget. Кодовые defaults: beam width 4; iterations 3; rate step 10; total budget 256; max discrete 64; max regions 8; max selected wells 8; coverage floor on; continuous population/iterations 0.

Доступные action families включают START, STOP, PROD_TO_INJ, RATE_PLATEAU_CHANGE, REGIONAL_SCALE и producer/injector regional scaling, если их разрешает compiled plan/config. Это доступный action space, не обещание, что каждый event был применён в финальном schedule.

DifferentialEvolution доступен для optional continuous refinement при соответствующей конфигурации. Это не основной default production optimizer path.

### Отдельная post-freeze search запись

Сохранённая запись относится к малому offline run: width 1, одна iteration, step 5, budget 16, max region 1, selected wells до 8, continuous population/iterations 0; compiled plan разрешал rate_plateau_change и stop. Она зафиксировала 15 challengers плюс baseline, но 0 surrogate и 0 CHDD calls. Не считать это оценённым optimization result и не связывать без provenance с CANDIDATE_SAFE.

## Constraints и экономика

ConstraintEngine проверяет/чинит schedule-level условия до provider; TrajectoryConstraintEngine оценивает trajectory-level ограничения. Case thresholds: injection ≤600 м³/сут, liquid ≤600 м³/сут, reservoir pressure ≥108 atm, producer BHP ≥50 atm, injector BHP ≤300 atm; compensation 0.85–1.15 — preference, 16 repairs mandatory.

В OPM metric BHP выражается bara. Минимум 50 atm равен 50.6625 bara. Доступный local final audit сообщает 50.0 bara, но сравнивает число с лимитом 50.0; до исправления unit-aware проверки итоговый BHP status — HOLD.

OfficialChddAdapter передаёт trajectory preserved organizer CHDD implementation. Суррогат не считает authoritative NPV. Точные replay economics config не полностью привязаны к manifest; исходные значения defaults не следует выдавать за доказанную конфигурацию этого конкретного replay.

## Один слайд numerical story

Role intent → SearchPlan → bounded Beam Search → WellST screening → constraints → Official CHDD ranking → separate Strict OPM physical evidence.

На слайде рядом с WellST обязательно писать provisional_pretrain / blind metrics null.

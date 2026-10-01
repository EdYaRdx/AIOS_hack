# AIOS Track 2 / Model Z — техническое досье для защиты

Срез реализации: validation freeze 68fff03c2184c83cee5b165884046e4fd67704dd.

Кандидат, заявленный в материалах как финальный: CANDIDATE_SAFE. Заявленная SHA-256 schedule: 7ec93189cdb22c2d4b3731492a4af9c4da60e6a82295bec07a448fc1108a8b9e.
Organizer-converted base SHA-256: 23e7379dedf71164e6821401eea4ccbc98184fe1c859cc9390355e1e08d7da6f.

Это досье описывает frozen implementation, а не желаемую архитектуру. Статус точных organizer result numbers подтверждается предоставленным командой brief; первичная опубликованная таблица/receipt в доступном проектном комплекте не найдена. Локальные final outputs находятся вне Git и не являются доказательством загрузки организаторам.

## 1. Executive summary

AIOS для Model Z соединяет role-scoped multi-agent planning, typed SearchPlanCompiler, bounded numerical search, WellST surrogate, отдельные constraint layers, сохранённый organizer Official CHDD и независимую physical validation. LLM не задаёт финальные дебиты, не моделирует пласт и не считает authoritative NPV.

По переданным как официальные validation values результат AIOS составляет 4666.4 млн руб. в OPM Flow и 4678.4 млн руб. в tNavigator; заявленное место Track 2 — третье. Classical benchmark указан как 5102.7 и 5141.3 млн руб. соответственно. Эти числа нельзя смешивать с локальным final replay (4544.521476075557 млн руб.) или историческим R1 campaign (11919.928708790138 млн руб.; uplift около 1.24%).

Критический independent audit finding: local final audit сравнил producer BHP limit 50 atm с наблюдаемыми 50.0 bara без конверсии. Поскольку 50 atm = 50.6625 bara, такой ряд не подтверждает прохождение ограничения. До корректного пересчёта и проверки статуса кандидата говорить «все физические ограничения пройдены» нельзя.

## 2. Organizer requirements and evidence hierarchy

Defense brief требует: формальную задачу и CHDD, путь к решению, AIOS/MAS architecture, surrogate и training data, metrics и simulator error, сравнение с Classical, petroleum interpretation, эффект на CHDD/production/injection, преимущества, reproducibility, scalability, closed contour, разбор конкретной скважины, runtime/hardware и sources.

При конфликте применён порядок: organizer requirements/results → код на freeze-коммите → final machine evidence → artifact manifests/metrics → project docs → analysis. Отсутствующая информация помечена UNVERIFIED или HYPOTHESIS.

Из просмотренного комплекта: техническое задание, case/model files, petroleum lecture, AIOS lecture/onboarding, CHDD methodology, final memo/screenshot и Classical schedule. Финальный memo доступен в предоставленном пользователем материале; exact public result table/receipt и upload receipt отсутствуют в доступном repository. Официальная страница события описывает программу/рамку, но не подтверждает здесь приведённые точные результаты: https://blueskyresearch.ru/hackathon_aios

## 3. Official result и три result surfaces

### Organizer validation

Значения, предоставленные командой как опубликованные organizer validation results:

| Сценарий | OPM Flow, млн руб. | tNavigator, млн руб. |
|---|---:|---:|
| AIOS | 4666.4 | 4678.4 |
| Classical Model Z | 5102.7 | 5141.3 |
| AIOS − Classical | −436.3 (−8.55%) | −462.9 (−9.00%) |

Заявленное место AIOS в Track 2 — 3. Exact primary publication artifact/receipt не приложен к проверенному комплекту; до его включения публичная provenance этих точных строк — UNVERIFIED. Не приписывать им final-award place.

Simulator spread по тем же значениям: AIOS 12.0 млн руб. (~0.26%), Classical 38.6 млн руб. (~0.76%). Допустимо сказать лишь: «На этом validation case управляющая последовательность AIOS показала меньшее расхождение ЧДД между OPM Flow и tNavigator». Это не доказывает универсальную точность, устойчивость или физическое превосходство.

### Local final pre-submission replay

Local ignored output reports candidate CANDIDATE_SAFE, schedule SHA выше, organizer-converted base SHA 23e7379d…, OPM Flow 2026.04, local CHDD 4544.521476075557 млн руб. и dedicated research container. Manifest says ready_to_upload; evidence of organizer receipt is absent. Это значение не является organizer validation.

Local manifest/audit declared constraints PASS, но независимая проверка единиц обнаружила возможное существенное нарушение producer BHP: наблюдается 50.0 bara при минимуме 50 atm (50.6625 bara). Повторно оценивайте с единообразными единицами до описания replay как прошедшего ограничения. Не изменять schedule/result в рамках этого документационного прохода.

### Historical pre-final research

R1-W6-RATE195: 11919.928708790138 млн руб.; historical baseline 11773.948156824054; delta +145.98055196608402 и uplift 1.2398606654427577% ≈ 1.24%. Это другой candidate, configuration/evidence surface и pre-final campaign, не submission NPV. Старый experiments/final_submission packet — также отдельный устаревший R1 artifact. Не сравнивать 11919→4666 или 4544→4666 как optimization uplift.

## 4. Formal problem

Объект: Model Z, runtime inventory 103 wells, monthly controls с 2007-01-01 включительно по 2025-09-01 исключительно (224 точки). Цель — максимизация organizer-defined CHDD/NPV для данного case.

Доступные в реализации controls/actions включают well rates, STOP/START, rate-profile/plateau changes, regional scale actions и producer-to-injector conversion, если это разрешено typed plan/config. Финальный набор зависит от скомпилированного SearchPlan; не утверждать, что каждое действие применялось в каждом run.

Case profile: injection ≤600 м³/сут; liquid production ≤600 м³/сут; average reservoir pressure ≥108 atm; producer BHP ≥50 atm; injector BHP ≤300 atm; 16 mandatory repair windows. Compensation ratio 0.85–1.15 — preference/diagnostic за трёхмесячное rolling window, не hard bound.

## 5. Architecture

Концептуальный runtime flow:

Scenario/evidence → Production Planner + Injection Planner → Coordinator и typed coordination → SearchPlanCompiler → SearchPlan → HierarchicalCandidateGenerator / BeamSearchOptimizer → schedule constraints/repair → trajectory provider (WellST для обычного screening) → trajectory validation/constraints → OfficialChddAdapter → ranking и serialization расписания.

Physical replay — отдельная evidence lane: candidate schedule → organizer-converted simulator inputs → Strict OPM Flow → trajectory extraction и physical constraints → Official CHDD. Обычный optimizer request автоматически не запускает этот путь.

## 6. MAS and interaction

Реализация: src/aios_track2/mas/, прежде всего live.py, typed contract modules и optimization runtime. Роли: Production Planner, Injection Planner, Coordinator. В live mode отдельные role-scoped invocations; это не обязательно ровно три network requests, так как tool calls/retries/optional coordinator review могут добавить вызовы.

Production Planner получает producer-focused bounded context; Injection Planner — injector/region-focused context. Их typed ProductionSearchIntent и InjectionSearchIntent несут scope, regions, time/window, разрешённые action families, direction, magnitude class, priority/reasons/confidence и exploration metadata. Финальных численных rates по скважинам там нет.

Координация может записывать PlannerConflict при пересечении scope, несовместимых региональных направлениях или давлении combined well budget. Coordinator возвращает typed scope/acceptance/conflict metadata. Выбранный scope меняет intents, которые идут к compiler. Но accepted/rejected IDs, conflict IDs и resolution text — trace metadata: не называйте их жёстким veto, пока downstream consumer не подтверждён. CoordinatorDecision сам не передаётся как численная команда; численный поиск получает скомпилированные bounded intents/SearchPlan.

### Live and offline modes

Offline mode использует OfflineTypedMasRunner: typed role outputs без внешних LLM requests, затем общий pipeline compile/search/constraints/trajectory/economics.

Live mode использует Polza при наличии конфигурации. При некоторых LLM/config/validation errors runtime может отбросить live intents и скомпилировать deterministic default/coverage-floor scope. Этот exception fallback — не то же самое, что запуск OfflineTypedMasRunner; называйте его deterministic fallback.

Корректная формулировка: внешний LLM необязателен для core search; совместимый local LLM — возможная замена provider/transport, но не подтверждённое production deployment. Один сохранённый post-freeze search был offline, однако имел ноль surrogate calls и ноль Official CHDD evaluations. Он не доказывает, что именно этот run породил CANDIDATE_SAFE.

## 7. SearchPlanCompiler and numerical optimizer

Compiler проверяет horizon, scope, roles, action families, well limits и budgets, после чего создаёт typed SearchPlan. LLM задаёт области поиска; numerical optimizer создаёт конкретные controls.

Основной обычный production search path — sparse hierarchical candidate generation с BeamSearchOptimizer, deduplication, bounded candidate budgets и optional coverage floor. Кодовые defaults: beam width 4, 3 iterations, rate step 10, total budget 256, max discrete 64, regions 8, selected wells 8, coverage floor enabled; continuous population/iterations по умолчанию 0. Эти defaults — не настройки каждого сохранённого campaign.

Action families могут включать START, STOP, PROD_TO_INJ, RATE_PLATEAU_CHANGE, REGIONAL_SCALE и role-specific regional scaling, в зависимости от config/compiled intent. DifferentialEvolution — optional continuous-refinement utility, не основной default path.

Post-freeze run record — отдельный небольшой offline search: width 1, одна iteration, step 5, budget 16, одна region, до 8 selected wells, continuous refinement 0. Compiled plan разрешал лишь rate-plateau change и stop. Зафиксированы 15 challengers плюс baseline, zero surrogate и zero CHDD evaluations. Это не scored campaign и не подтверждает candidate lineage.

## 8. WellST surrogate

Canonical artifact: wellst-v1-ec95df7f7c95. Manifest: fidelity=provisional_pretrain, blind_metrics=null, high_fidelity_top_k_status=not_run, seed 42, два сценария, 46 350 valid points, dataset version model-z-opm-reconciled-plus-pilot-20260902-unique01-04. Рядом с artifact нет split manifest; нельзя называть метрики test accuracy или blind generalization.

Конфигурация: 103 wells; static 17, initial 8, controls 7, targets 8; well embedding 24; static/control hidden 48; hidden 128; GRU layers 1 и 1; dropout 0.05; set mixer; absolute prediction.

Forward path, сверенный в src/aios_track2/surrogate/wellst_backend.py: per-well static/initial/control encoders и well-ID embedding → fusion → per-well GRU1 → masked cross-well mean pooling → context encoder → sigmoid-gated mixing → per-well GRU2 → output head.

Targets в contract order: WLPR, WOMR, WWIR, BHP, THP, monthly liquid, monthly oil, monthly injection. Метрики ниже — artifact-recorded MAE/RMSE/bias в единицах targets dataset; не превращать в проценты accuracy. Семантика split и единицы не полностью определены сопровождающим split manifest.

| Target | MAE | RMSE | Bias |
|---|---:|---:|---:|
| BHP | 30.851624 | 43.272717 | 0.157065 |
| Monthly injection | 39.024178 | 112.720222 | 4.957013 |
| Monthly liquid | 33.184040 | 59.463691 | 4.253778 |
| Monthly oil | 28.540523 | 52.409107 | 3.549118 |
| THP | 24.077490 | 34.703589 | 2.770935 |
| WLPR | 2.528555 | 4.224727 | −1.491383 |
| WOMR | 1.494583 | 2.925848 | −0.605212 |
| WWIR | 7.584164 | 23.547817 | −6.875522 |

Additional artifact aggregates: field aggregate MAE injection 1162.065516, liquid 928.307160, oil 553.482612; final cumulative MAE injection 5864.826932, liquid 2877.266978, oil 2122.272452. Это значения из artifact; отсутствие split semantics запрещает test/generalization claims.

Training provenance: best epoch 92, best validation loss 420.8995, RTX 5070 / CUDA 12.8 / Python 3.12.10 / torch 2.9.1+cu128. Не выводить из training provenance deployment hardware requirements или наличие clean blind test.

## 9. Constraints and safety

ConstraintEngine выполняет schedule-level feasibility и repair overlay; TrajectoryConstraintEngine проверяет trajectory-level rates/pressures. Repair windows — обязательные case overlays. Pressure comparisons требуют нормализации единиц. В metric OPM BHP — bara, поэтому минимум 50 atm надо сравнивать с 50.6625 bara, а не 50.0.

Local final audit указывает minimum active producer BHP 50.0 bara и сравнивает его с limit 50.0, обозначенным bara; это размерностно не согласовано с case profile 50 atm. На доступных данных статус — HOLD / вероятный non-pass, требуется unit-aware replay/audit. Этот документ не переписывает audit artifact или schedule.

Отсутствующий trajectory metric должен показываться UNKNOWN, не PASS. Не утверждать, что весь candidate-promotion pipeline fail-closed, пока не проверены все gate и ветки UNKNOWN.

## 10. Organizer economics / Official CHDD

OfficialChddAdapter адаптирует simulated/predicted trajectory к сохранённой organizer implementation: external/organizer/chdd/original/extracted/CHDD_PYTHON/chdd_model.py. Поток: trajectory → organizer economics → CHDD → candidate ranking. WellST прогнозирует физические targets; optimizer ищет controls; ни один из них и ни LLM не поставляет отдельную авторитетную самодельную формулу NPV.

В сохранённой реализации defaults: oil price 28 000 RUB/t; deductions 19 600 RUB/t; oil OPEX 40 RUB/t; liquid OPEX 100 RUB/t; injection OPEX 30 RUB/m³; annual fund 1m/well; pump 1.8m; profit tax 25%; property tax 2.2%; WACC 10%; depreciation 0; startup 1m; conversion 5m. Точная project config local final replay не полностью вложена в delivery manifest; это defaults organizer implementation, не доказанные настройки replay.

## 11. Physical validation and delivery provenance

Локальная папка outputs/post_freeze_final_case/final_delivery/ игнорируется Git. Она содержит schedule, submission manifest и audit. Schedule hash соответствует объявленной CANDIDATE_SAFE identity; manifest фиксирует converted base hash, OPM Flow 2026.04, image digest sha256:18c497f6a918c160cd290081d4163abf6e2c349797e18e3b5669c9095044adff, 224 месяца и local runtime около 1007.21 s (Flow около 981.59 s). Это локальные измерения контейнера. Для финального run не зафиксирован воспроизводимый host hardware profile.

Пакет указывает ready_to_upload; organizer receipt отсутствует. Нельзя утверждать, что artifact получен/принят организатором, опираясь лишь на local packet. Tracked experiments/final_submission packet — другой pre-final R1-W6-RATE195 с SHA 001334e2… и CHDD 11919.928708790138; он отмечен blocked pre-final constraints и не является CANDIDATE_SAFE.

## 12. Classical comparison

Official CHDD values указаны в §3; для evidence-пакета всё ещё нужен exact public receipt. Read-only schedule comparison использовал organizer Classical Model Z file (локальный, не tracked; SHA-256 232FC6B60B202B81F42EE71E4E00FC4F5D4D9C58067D42A65E57011D3BCAE0B6) и локальный CANDIDATE_SAFE schedule.

| Дата/объём | Classical | CANDIDATE_SAFE | Источник и интерпретация |
|---|---:|---:|---|
| 2007-01-01, active producers | 59 | 60 | Parsed schedule controls |
| 2007-01-01, injectors | 13 | 13 | Parsed schedule controls |
| 2007-01-01, producer LRAT setpoint sum | 406.841979 м³/сут | 600 м³/сут | Schedule controls, не realized production |
| 2007-01-01, injection setpoint sum | 595 м³/сут | 550 м³/сут | Schedule controls, не realized injection |
| 2007-01-01, well 6 injector setpoint | 79.256559 м³/сут | 10 м³/сут | Только schedule-level example |
| 2010-01-01, producers | 61 | 61 | Parsed schedule controls |
| 2010-01-01, injectors | 20 | 18 | Parsed schedule controls |
| 2010-01-01, producer LRAT setpoint sum | 541.019609 м³/сут | 600 м³/сут | Schedule controls |
| 2010-01-01, injection setpoint sum | 594.999998 м³/сут | 600 м³/сут | Schedule controls |
| Well 6, reopening after shut period | 74.484718 м³/сут in Apr 2010 | 8.9552238806 м³/сут in Apr 2010 | Schedule setpoints; recheck date/source before slide use |

Classical schedule содержит 370 control steps и 102 IDs; candidate schedule — 224 monthly points и 103 IDs. Snapshot parsing conventions and IDs differ; приведённые строки — schedule-level evidence. В выбранных snapshots у Classical больше distinct per-well rate values, у CANDIDATE_SAFE — меньше повторяющихся levels. Это не устанавливает универсальное quantization правило optimizer. Ни одно сравнение не является realized trajectory production.

### What we know / infer / need replay for

**Observed:** organizer-reported CHDD (с оговоркой о receipt); schedule rates/status на указанные даты; разные well-level injection allocations.

**Mechanism:** injection volume alone не определяет value. Важны injectivity, pressure support, displacement front, producer response amplitude/lag, water breakthrough, drawdown и spatial allocation. Это petroleum mechanisms из organizer materials, не причинный анализ данного candidate.

**Hypothesis:** разные temporal/spatial controls могли повлиять на CHDD gap. Matching AIOS/Classical Strict OPM trajectories или matched per-well ablation не найдены.

**Нужен replay:** общий simulator/version/initial state и economics; monthly oil/liquid/injection/pressure trajectories; uncertainty-controlled well counterfactuals. До этого physical cumulative oil/injection difference и exact per-well CHDD attribution недоступны.

## 13. Why Classical CHDD is higher

Наблюдение: в предоставленных validation figures Classical имеет больший CHDD на 436.3 млн руб. OPM и 462.9 млн руб. tNavigator. Schedule snapshots показывают более тонкие rate values и другую injection distribution у Classical. Возможные факторы: allocation, timing, candidate coverage, surrogate error, search budget; доступные evidence не изолируют их причинный эффект.

Нельзя заявлять global optimum. Post-freeze search record имел ноль model/economic evaluations и не объясняет lineage финального кандидата.

## 14. Petroleum-specific interpretation

Для waterflooding ценность injector не равна объёму injection. Полезный response зависит от injectivity, связности, pressure field, движения displacement front и delayed producer response; высокий drawdown и лишняя вода могут иметь adverse effects. Одного compensation ratio недостаточно. Schedule differences мотивируют гипотезы, но без matched physical replay не доказывают причину CHDD gap или изменение cumulative oil.

## 15. Advantages versus Classical workflow

Защищаемые system-level свойства: typed planner contracts; bounded action search; явные границы schedule/trajectory/economics; organizer CHDD adapter; machine-readable artifacts/hashes; offline operation без external LLM; Docker-packaged runtime. Это архитектурные свойства, не доказательство экономического превосходства над Classical или меньшей стоимости вычислений во всех средах.

## 16. Reproducibility

Известные provenance: freeze 68fff03c2184c83cee5b165884046e4fd67704dd; candidate CANDIDATE_SAFE; schedule SHA выше; converted base SHA выше; artifact wellst-v1-ec95df7f7c95; seed 42; OPM Flow 2026.04; Docker image digest и local runtime в §11; parse-back schedule и hashes в локальном пакете.

Не хватает: organizer upload receipt; exact CHDD project config в local packet; согласованного unit-reconciled final BHP audit; измерений host hardware; независимо повторённого replay финального пакета. Reproducibility claim должен указывать, что именно проверено.

## 17. Scalability

Повторно используемые abstraction: typed MAS contracts, compiler, search interfaces, constraint/provider boundaries, CHDD adapter. Field-specific: well inventory, static/initial features, regions, training data, simulator conversion, constraints, economics. Новое месторождение требует mapping данных, конфигурации, representative high-fidelity labels и валидации. Переносимость — архитектурная возможность, не доказательство zero-shot generalization.

## 18. Closed contour and external LLM

Core search работает в offline typed MAS без внешнего LLM/API; optimizer, constraints, surrogate/provider и CHDD остаются в downstream pipeline. С POLZA_API_KEY live agents формируют typed SearchPlan intent; без ключа доступен offline typed MAS. Live LLM не является обязательным для optimization. Совместимый local LLM — возможная замена provider/transport, не протестированный deployment.

## 19. Demo and UI state

В проверенном UI branch навигация: Обзор → Оптимизация → Запуски → Физическая верификация → Настройка → Техническое. Скрипт должен различать saved predicted run и physical validation; optimizer replay не равен Strict OPM. Проверенная ветка содержит старые labels/candidate references; исправления local UI review находятся только в сохранённом uncommitted stash, не в origin/ui. Эта документационная задача UI branch не меняет. См. docs/defense/05_DEMO_SCRIPT.md.

## 20. Presentation structure

Семиминутная история: (1) результат и caveat; (2) objective/constraints; (3) architecture/authority boundaries; (4) MAS interaction и bounded search; (5) WellST evidence/limits; (6) Classical comparison без causal overclaim; (7) reproducibility, next steps, честный HOLD. Полный script и тайминг: docs/defense/01_PRESENTATION_7MIN.md.

## 21. Jury questions

Подготовлены короткие ответы: зачем три роли; MAS ли это больше трёх prompts; global objective; зачем LLM; MAS uplift; surrogate quality/test split/BHP error; Classical CHDD; неизвестный production delta; continuous optimization и RL; перенос; runtime/cost; internet/fallback; missing pressure; safety; отличие от optimizer wrapper. См. docs/defense/06_JURY_QA.md.

## 22. Limitations

- Exact organizer result table/receipt и upload receipt отсутствуют в проверенных project evidence.
- Local producer-BHP audit, вероятно, сравнивает bara и atm без конверсии; constraint-qualified статус не разрешён.
- WellST — provisional pretraining; blind metrics null; рядом нет split manifest; high-fidelity top-K status not run.
- Lineage финального candidate из post-freeze search не доказан; тот run записал zero surrogate/CHDD calls.
- Нет matching AIOS/Classical physical trajectories или causal well attribution.
- Текущая committed UI branch не синхронизирована с local UI review fixes.
- Не подтверждены hardware profile, provenance final CHDD config, measured API cost и transfer на новое месторождение.

## 23. Claims policy

Не заявлять: global optimum; MAS-caused NPV uplift; perfect/high-fidelity/blind-tested surrogate; AIOS economically beats Classical; universal simulator stability; well вызвала точную CHDD delta; surrogate replaces simulator; LLM selects final rates; local 11919.928708790138 является submission NPV; все final physical constraints pass; organizer получил пакет без receipt.

Безопасные claims должны называть evidence surface, candidate и environment. Разделять observation, general mechanism и hypothesis.

## 24. Roadmap

1. Пересчитать final trajectory constraints с явной bara↔atm conversion и сверить audit.
2. Приложить organizer validation table и receipt final artifact, привязать к candidate/hash.
3. Получить matching AIOS/Classical trajectories и провести controlled ablations.
4. Добавить clean train/dev/blind split, high-fidelity top-K labels, uncertainty/OOD evaluation.
5. Запустить measured continuous refinement и более широкий search с сохранённой lineage.
6. Опубликовать UI review fixes на разрешённой ветке и повторить проверку demo path.
7. Зафиксировать runtime, hardware, resource usage и per-cycle API/inference cost.

## 25. Source map

- Frozen implementation: src/aios_track2/mas/, runtime/optimize.py, search/, surrogate/, constraints/, economics/, api/ui.py.
- Requirements/case: docs/organizer/ и preserved external organizer materials.
- CHDD: external/organizer/chdd/original/extracted/CHDD_PYTHON/chdd_model.py.
- Final local packet, ignored/not tracked: outputs/post_freeze_final_case/final_delivery/.
- Отдельный stale historical packet: experiments/final_submission/.
- Surrogate artifact/metrics: canonical artifact store for wellst-v1-ec95df7f7c95.
- OPM Flow reference manual (primary unit source): https://opm-project.org/wp-content/uploads/2022/05/OPM_Flow_Reference_Manual_2022-04_Rev-0_Reduced.pdf
- Defense index/audit: docs/defense/README.md, docs/defense/08_EVIDENCE_MATRIX.md, docs/defense/10_DOCUMENTATION_FINAL_AUDIT.md.

## 26. Closing statement

AIOS демонстрирует bounded, auditable architecture для typed agent planning, numerical candidate generation, surrogate screening, explicit constraints и organizer economics. Предоставленные validation figures показывают CHDD ниже Classical в этом case, но не устанавливают причину. В local final evidence есть producer-BHP unit discrepancy; её нужно разрешить прежде, чем заявлять полностью constraint-qualified physical candidate.

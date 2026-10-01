# Описание решения для итогового PDF

## AIOS Track 2 / Model Z

Команда ROMASHKA_misis_guap_udgu_izhgtu разработала AIOS для поиска месячной последовательности управления Model Z. В рассматриваемом case inventory содержит 103 скважины и 224 месяца: с 1 января 2007 года включительно по 1 сентября 2025 года исключительно. Цель — максимизация organizer-defined CHDD при ограничениях на добычу жидкости, закачку, давление и обязательные ремонтные окна.

По переданным команде organizer validation values, AIOS получила CHDD 4666.4 млн рублей в OPM Flow и 4678.4 млн рублей в tNavigator; заявленное место — третье в Track 2. Classical Model Z в тех же сообщённых таблицах имеет 5102.7 и 5141.3 млн рублей. Перед публикацией PDF необходимо приложить первичную organizer result table или receipt, поскольку точный публичный источник чисел не найден в проверенном комплекте. Эти значения нельзя подменять локальным replay или историческими исследованиями.

## Архитектура

Система разделяет планирование, численный поиск, моделирование траектории, ограничения и экономику. Production Planner и Injection Planner работают с role-scoped контекстами и выдают typed search intents. Coordinator согласует области поиска и фиксирует coordination/conflict evidence. SearchPlanCompiler проверяет допустимый горизонт, скважины, event families и budget, затем создаёт SearchPlan. Numerical optimizer генерирует конкретные candidate controls; LLM не назначает финальные дебиты и не вычисляет NPV.

Обычный screening path использует WellST trajectory surrogate и Official CHDD adapter. Physical validation — отдельная дорожка с Strict OPM Flow и проверкой физических trajectories. Surrogate score сам по себе не является physical replay или organizer validation.

## Agents и режимы работы

В live mode три отдельные role-scoped invocations используют Polza API при наличии конфигурации. Typed intents описывают области, направления, классы действий и confidence, но не содержат итоговых численных well rates. Coordinator может фиксировать конфликты scope/direction/budget и выбирать scopes, которые продолжат путь к compiler. Некоторые acceptance/conflict fields сохраняются как trace metadata; документация не трактует их как универсальный downstream veto.

В offline mode OfflineTypedMasRunner формирует typed intents без внешних LLM calls и передаёт их в тот же downstream search path. Некоторые live runtime exceptions ведут к deterministic default/coverage-floor scope; это exception fallback, а не тот же typed offline runner. Совместимый local LLM — архитектурная возможность, не подтверждённое production deployment.

## WellST surrogate

Канонический WellST artifact имеет 103 wells, 17 static features, 8 initial features, 7 controls, 8 targets, embedding dimension 24 и hidden dimension 128. Per-well encoders и GRU формируют временные признаки; masked cross-well pooling и context encoder агрегируют поле; gated mixing возвращает контекст в well representations; второй GRU и output head предсказывают trajectory targets.

Artifact помечен provisional_pretrain; blind_metrics отсутствуют; high_fidelity_top_k_status равен not_run. Метрики MAE/RMSE/bias сохранены в artifact, но split manifest рядом нет, чтобы назвать их независимой test accuracy. Поэтому surrogate рассматривается как screening model, а не как проверенная blind-generalization модель или замена симулятора.

## Ограничения и экономика

Schedule-level ConstraintEngine выполняет feasibility и repair overlay. TrajectoryConstraintEngine проверяет trajectory-level rates и pressures. Case thresholds: injection и liquid до 600 м³/сут, average reservoir pressure не ниже 108 atm, producer BHP не ниже 50 atm, injector BHP не выше 300 atm; обязательны 16 repair windows. Compensation ratio 0.85–1.15 — preference/diagnostic, не hard constraint.

В OPM metric BHP выражается в bara. Поэтому минимум 50 atm должен сравниваться с 50.6625 bara. В local final output зафиксирован active producer BHP 50.0 bara, а audit сравнил его с 50.0 без конверсии. Это HOLD: до unit-aware audit нельзя заявлять, что local candidate прошёл все physical constraints.

OfficialChddAdapter передаёт trajectory сохранённой organizer CHDD implementation, которая считает экономику и ранжирует candidates. LLM и surrogate не являются источником authoritative NPV; optimizer не подменяет Official CHDD самодельной формулой. Точная конфигурация CHDD local replay должна быть связана с manifest для точного воспроизведения.

## Сравнение с Classical

В сообщённых validation results Classical превышает AIOS на 436.3 млн рублей в OPM (8.55%) и 462.9 млн рублей в tNavigator (9.00%). У AIOS OPM↔tNavigator spread 12.0 млн рублей (~0.26%), у Classical 38.6 млн рублей (~0.76%). Это арифметика данного case, не доказательство общей точности, стабильности или превосходства.

Read-only schedule comparison показывает различия control setpoints. На 1 января 2007 года Classical задаёт 79.256559 м³/сут закачки в well 6 против 10 м³/сут в CANDIDATE_SAFE; суммарные injection setpoints тогда 595 и 550 м³/сут соответственно. Это schedule-level observation, не realized production. Matching trajectories обоих schedules на одном simulator/environment не найдены; точные cumulative oil/liquid/injection differences и причинный вклад скважины неизвестны.

Petroleum mechanisms объясняют, почему объём закачки недостаточен сам по себе: важны injectivity, pressure support, displacement front, response lag и распределение добычи. Здесь это возможные механизмы, не доказанная причина CHDD gap. Причинный вывод требует matched simulator replay и controlled ablation.

## Воспроизводимость и статус финального кандидата

Freeze commit: 68fff03c2184c83cee5b165884046e4fd67704dd. Заявленная identity кандидата CANDIDATE_SAFE привязана к schedule SHA-256 7ec93189cdb22c2d4b3731492a4af9c4da60e6a82295bec07a448fc1108a8b9e; organizer-converted base SHA-256 — 23e7379dedf71164e6821401eea4ccbc98184fe1c859cc9390355e1e08d7da6f. Local packet указывает OPM Flow 2026.04, Docker image digest sha256:18c497f6a918c160cd290081d4163abf6e2c349797e18e3b5669c9095044adff и runtime около 1007 секунд в dedicated container. Это local ignored artifact; packet говорит ready_to_upload, organizer receipt не найден.

Ограничения reproducibility: producer BHP требует unit-aware сверки; exact CHDD config не полностью приложен; final hardware profile не зафиксирован; post-freeze search record не устанавливает lineage финального кандидата; official receipt следует добавить.

## Масштабируемость и ограничения

Переиспользуемы contracts, compiler, optimizer/provider boundaries, constraint interfaces и economics adapter. Well inventory, признаки, regions, simulator conversion, economics, constraints и training data WellST специфичны для месторождения. Перенос требует data mapping, новых high-fidelity labels и validation. Zero-shot generalization не подтверждена.

Не заявляются global optimum, доказанный MAS uplift, high-fidelity surrogate, blind-test quality, экономическое превосходство над Classical, universal stability, causal NPV attribution отдельной скважине или получение final packet без receipt. Исторический R1-W6-RATE195 с CHDD 11919.928708790138 млн рублей и uplift около 1.24% — отдельный pre-final research result, не submission NPV.

## Источники

Техническое задание и organizer materials: docs/organizer и preserved external materials; frozen implementation: src/aios_track2; Official CHDD: external/organizer/chdd/original/extracted/CHDD_PYTHON/chdd_model.py; local final manifest/audit: ignored outputs/post_freeze_final_case/final_delivery; surrogate artifact: wellst-v1-ec95df7f7c95. Единицы OPM описаны в OPM Flow Reference Manual: https://opm-project.org/wp-content/uploads/2022/05/OPM_Flow_Reference_Manual_2022-04_Rev-0_Reduced.pdf.

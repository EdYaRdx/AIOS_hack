# Classical Model Z vs AIOS — результаты и расписания

## Сравнение CHDD

Значения ниже переданы командой как organizer validation results; первичная таблица/receipt не приложена к проверенному комплекту. До приложения источника provenance точных строк остаётся UNVERIFIED.

| Система | OPM Flow, млн руб. | tNavigator, млн руб. |
|---|---:|---:|
| AIOS | 4666.4 | 4678.4 |
| Classical Model Z | 5102.7 | 5141.3 |
| AIOS минус Classical | −436.3 (−8.55%) | −462.9 (−9.00%) |

Classical выше по абсолютному CHDD в этом validation case. AIOS OPM↔tNavigator spread — 12.0 млн (~0.26%), Classical — 38.6 млн (~0.76%). Допустим лишь вывод о меньшем расхождении на этих двух результатах; это не доказывает универсальную точность, стабильность или physical superiority.

## Источники и пределы сравнения

- Classical schedule: локальный Model_Z_Validation_max_sch.inc, SHA-256 232FC6B60B202B81F42EE71E4E00FC4F5D4D9C58067D42A65E57011D3BCAE0B6; файл не tracked.
- AIOS schedule: CANDIDATE_SAFE из ignored local output, SHA-256 7ec93189cdb22c2d4b3731492a4af9c4da60e6a82295bec07a448fc1108a8b9e.
- Это schedule-level controls, не matching trajectory simulations. Classical содержит 370 control steps / 102 IDs; candidate — 224 monthly steps / 103 IDs.
- Общие realized cumulative oil/liquid/injection trajectories для двух schedules отсутствуют.

## Повторно проверенные snapshots

| Дата / показатель | Classical | CANDIDATE_SAFE | Источник |
|---|---:|---:|---|
| 2007-01-01: активные producers | 59 | 60 | parsed schedule statuses |
| 2007-01-01: injectors | 13 | 13 | parsed schedule statuses |
| 2007-01-01: explicit shut wells | 14 | 30 | parsed statuses; знаменатели отличаются |
| 2007-01-01: producer LRAT setpoint total | 406.841979 м³/сут | 600 м³/сут | schedule setpoints |
| 2007-01-01: injection setpoint total | 595 м³/сут | 550 м³/сут | schedule setpoints |
| 2007-01-01: well 6 injection setpoint | 79.256559 м³/сут | 10 м³/сут | schedule setpoint |
| 2010-01-01: active producers | 61 | 61 | parsed schedule statuses |
| 2010-01-01: injectors | 20 | 18 | parsed schedule statuses |
| 2010-01-01: explicit shut wells | 9 | 24 | parsed statuses; inventory scope differs |
| 2010-01-01: producer LRAT setpoint total | 541.019609 м³/сут | 600 м³/сут | schedule setpoints |
| 2010-01-01: injection setpoint total | 594.999998 м³/сут | 600 м³/сут | schedule setpoints |
| 2010-04: well 6 after shut interval | 74.484718 м³/сут | 8.9552238806 м³/сут | reopening month setpoint |

Число shut wells нельзя напрямую сопоставлять без общего inventory знаменателя. В snapshots Classical имеет больше distinct per-well rate values; candidate — больше повторяющихся levels. Это только наблюдение по двум schedules, не универсальное правило quantization optimizer. Не называйте controls «continuous» без доказательства. Перед показом перепроверьте parser output и даты.

## Well 6: безопасная интерпретация

Наблюдение: в январе 2007 Classical задаёт injection setpoint well 6 около 79.26 м³/сут, CANDIDATE_SAFE — 10; field totals — 595 и 550 м³/сут. После shut interval в апреле 2010 указаны 74.484718 и 8.9552238806 м³/сут.

Это разные control allocations. Данные не доказывают изменение нефтеотдачи или вклад well 6 в CHDD gap.

## Petroleum interpretation: fact, mechanism, hypothesis

**Observed:** сообщённые CHDD results и отличающиеся schedule setpoints/statuses на выбранных датах.

**Mechanism:** ценность injector зависит не только от объёма, но от injectivity, pressure support, движения displacement front, producer response lag/amplitude, water breakthrough, drawdown и пространственного распределения. Это общий petroleum mechanism из материалов организаторов, не причинный анализ данного schedule.

**Hypothesis:** различия allocation/timing могли повлиять на CHDD gap. Matching AIOS/Classical Strict OPM trajectories и matched per-well ablation не найдены.

**Для causal proof:** одинаковые initial state, simulator/version, conversion/economics; monthly oil/liquid/injection/pressure outputs; затем controlled well/regional ablations.

## Что известно

- CHDD: значения предоставлены как organizer validation; receipt нужен.
- Production/injection controls: известны setpoints в перечисленных snapshots.
- Реализованные cumulative production/injection: общие trajectories отсутствуют.
- Well-level economic attribution: неизвестна без matching replay/ablation.

## Формулировка для защиты

«В приведённых validation values Classical выше по абсолютному CHDD. На schedule level различаются well-specific rates и распределение закачки, например по well 6. Petroleum mechanisms объясняют, почему allocation может иметь значение, но matching trajectories нет; мы не утверждаем причинный вклад конкретной скважины или точное снижение добычи».

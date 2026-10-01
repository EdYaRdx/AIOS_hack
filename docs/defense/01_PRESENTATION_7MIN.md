# Сценарий защиты — 7 минут

**Общее время: 7:00.** Числа результата следует сопровождать пометкой, что это organizer validation values, предоставленные командой; точный organizer receipt ещё нужно приложить. Не смешивать их с local replay и историческим R1.

## Слайд 1 — Результат и рамка

- **TITLE:** AIOS Track 2 / Model Z: результат и границы доказательств
- **CORE MESSAGE:** Мы построили управляемый AIOS pipeline; сообщённый organizer validation результат — третье место Track 2.
- **WHAT IS ON SLIDE:** OPM/tNavigator значения AIOS и Classical; компактная схема pipeline; одна строка «validation, не local replay».
- **EXACT NUMBERS:** AIOS OPM 4666.4 млн руб.; tNavigator 4678.4 млн руб.; место 3. Classical: 5102.7 / 5141.3 млн руб. Эти значения переданы как опубликованные результаты; добавить ссылку/скрин организатора в итоговый PDF.
- **WHAT TO SAY:** «Мы решали задачу управления Model Z на 103 скважинах и 224 месячных шагах. По переданным нам organizer validation results AIOS занял третье место Track 2: 4666.4 млн рублей в OPM и 4678.4 в tNavigator. Сегодня покажу, как разделены планирование, численный поиск, физическая оценка и экономика, а также где результат уступает classical benchmark».
- **MAX TIME:** 0:35
- **TRANSITION TO NEXT SLIDE:** «Сначала — точная постановка задачи и ограничения».
- **POSSIBLE JURY QUESTION:** «Эти числа из local Strict OPM?» — «Нет, это отдельная organizer validation surface; локальный replay имеет другое значение и не подменяет validation».

## Слайд 2 — Формальная задача

- **TITLE:** Максимизировать CHDD при технологических ограничениях
- **CORE MESSAGE:** Objective экономический, а control space подчинён давлению, лимитам и обязательным ремонтам.
- **WHAT IS ON SLIDE:** Model Z; monthly horizon; production/injection controls; твердые ограничения отдельно от compensation preference.
- **EXACT NUMBERS:** 103 wells; 224 месяца; 2007-01-01 inclusive — 2025-09-01 exclusive; injection ≤600 м³/сут; liquid ≤600 м³/сут; reservoir pressure ≥108 atm; producer BHP ≥50 atm; injector BHP ≤300 atm; 16 repair windows; compensation ratio 0.85–1.15 — preference/diagnostic.
- **WHAT TO SAY:** «Это не просто максимизация дебита. Нужно выбрать месячные режимы добычи и закачки, соблюдая лимиты жидкости, воды, давления и ремонтные окна. Компенсационный диапазон в данном case — предпочтение, а не жёсткое ограничение».
- **MAX TIME:** 0:50
- **TRANSITION TO NEXT SLIDE:** «Чтобы решать эту задачу безопасно, мы разделили полномочия между слоями».
- **POSSIBLE JURY QUESTION:** «Компенсация — hard constraint?» — «Нет, в case это preference/diagnostic 0.85–1.15».

## Слайд 3 — Архитектура и authority boundaries

- **TITLE:** LLM планирует область поиска, численный слой задаёт controls
- **CORE MESSAGE:** У агентов нет прямого физического, экономического или rate-setting authority.
- **WHAT IS ON SLIDE:** Scenario/evidence → два planner intents → Coordinator → SearchPlanCompiler → numerical optimizer → constraints → WellST → Official CHDD; physical replay показан отдельной дорожкой.
- **EXACT NUMBERS:** Три роли: Production Planner, Injection Planner, Coordinator. Четыре ключевые границы: typed intent, SearchPlan, trajectory, Official CHDD.
- **WHAT TO SAY:** «Планировщики работают каждый со своим контекстом и предлагают ограниченные search intents. Coordinator формирует typed coordination; compiler проверяет scope и разрешённые actions. Только numerical optimizer конкретизирует controls. Суррогат прогнозирует trajectory, а CHDD считается сохранённой реализацией организаторов. Strict OPM — отдельная физическая проверка».
- **MAX TIME:** 1:05
- **TRANSITION TO NEXT SLIDE:** «Покажу, что именно обменивают агенты и как это превращается в поиск».
- **POSSIBLE JURY QUESTION:** «Coordinator может запретить решение?» — «Он влияет на выбранные scopes и фиксирует coordination metadata; не следует описывать trace IDs как downstream veto».

## Слайд 4 — MAS и bounded optimizer

- **TITLE:** Typed multi-agent planning → bounded numerical search
- **CORE MESSAGE:** MAS структурирует намерение поиска; candidate controls создаёт оптимизатор.
- **WHAT IS ON SLIDE:** Production Planner / Injection Planner → conflict evidence → Coordinator → SearchPlanCompiler → sparse hierarchical candidates / Beam Search; live/offline modes.
- **EXACT NUMBERS:** В кодовых defaults: beam width 4, 3 iterations, rate step 10, budget 256, coverage floor on; continuous refinement default 0. Post-freeze saved search использовал другой budget 16 и выполнил 0 surrogate/CHDD evaluations — это не lineage финального кандидата.
- **WHAT TO SAY:** «Это MAS не сводится к свободному тексту: роли отдают typed scope, direction и event intent, после чего compiler ограничивает план. Offline typed MAS работает без внешнего API. В live режиме Polza вызывает отдельные role-scoped агенты; при некоторых ошибках runtime переходит к deterministic default scope, а не запускает тот же offline runner».
- **MAX TIME:** 1:05
- **TRANSITION TO NEXT SLIDE:** «Для быстрого screening trajectories используется WellST, но мы не выдаём её за физический симулятор».
- **POSSIBLE JURY QUESTION:** «Доказал ли MAS uplift?» — «Нет, matched A/B с одинаковым optimizer и search budget не проводился».

## Слайд 5 — WellST surrogate и качество evidence

- **TITLE:** WellST ускоряет screening, но остаётся provisional
- **CORE MESSAGE:** Модель оценивает многоскважинную временную динамику; physical truth и NPV authority остаются отдельно.
- **WHAT IS ON SLIDE:** Encoders + well embedding → GRU → cross-well pooling/context → gated mixing → GRU → 8 targets; пометка provisional_pretrain / blind metrics null.
- **EXACT NUMBERS:** 103 wells; 17 static + 8 initial + 7 controls; embedding 24; hidden 128; 8 targets. Примеры MAE: WLPR 2.528555; WOMR 1.494583; WWIR 7.584164; BHP 30.851624; monthly oil 28.540523, в target units artifact.
- **WHAT TO SAY:** «WellST объединяет статические, начальные и управляющие признаки, моделирует временную динамику по скважинам, агрегирует межскважинный контекст и выдаёт восемь targets. Artifact помечен provisional_pretrain, blind_metrics отсутствуют, поэтому эти ошибки не называем test accuracy и не делаем claim о blind generalization».
- **MAX TIME:** 1:00
- **TRANSITION TO NEXT SLIDE:** «Теперь сравним систему с Classical — по CHDD и только тем control-различиям, которые реально измерены».
- **POSSIBLE JURY QUESTION:** «Почему BHP MAE такой большой?» — «Метрика записана в artifact units; без split/units context и целевого анализа нельзя трактовать её как accuracy или объяснять причину одним фактором».

## Слайд 6 — Classical comparison

- **TITLE:** Classical выше по CHDD; schedule показывает разные стратегии управления
- **CORE MESSAGE:** Экономический проигрыш признаём; наблюдения расписаний не доказывают причинность.
- **WHAT IS ON SLIDE:** Таблица CHDD; OPM/tNavigator spreads; один schedule snapshot well 6; labels “reported validation” и “schedule-level”.
- **EXACT NUMBERS:** Δ OPM −436.3 млн (−8.55%); Δ tNavigator −462.9 млн (−9.00%). Simulator spread: AIOS 12.0 млн (~0.26%), Classical 38.6 млн (~0.76%). 2007-01 well 6 injection setpoint: Classical 79.256559, CANDIDATE_SAFE 10 м³/сут; field injection totals 595 и 550 м³/сут соответственно.
- **WHAT TO SAY:** «Classical получил больший CHDD — разница по приведённым validation значениям составляет около 8.5–9%. В расписании различается распределение закачки: в январе 2007 у well 6 заданы 79.26 против 10 м³/сут. Это observation setpoints, не доказательство изменения нефтеотдачи. Мы не располагаем matching physical trajectories и не приписываем gap одной скважине».
- **MAX TIME:** 1:20
- **TRANSITION TO NEXT SLIDE:** «Завершу тем, что воспроизводится уже сейчас и что необходимо закрыть до сильного физического claim».
- **POSSIBLE JURY QUESTION:** «Почему Classical выше?» — «Есть проверяемые hypotheses о распределении, timing, search coverage и surrogate error, но причинный ответ требует matched replay/ablation».

## Слайд 7 — Reproducibility, limitation, next steps

- **TITLE:** Проверяемость важнее чрезмерного claim
- **CORE MESSAGE:** Candidate identity и local replay задокументированы, но BHP unit audit требует разрешения.
- **WHAT IS ON SLIDE:** Freeze commit, candidate/hash, OPM version, local value явно отделён от official; красная пометка HOLD по BHP и список следующих evidence gates.
- **EXACT NUMBERS:** Freeze 68fff03c2184c83cee5b165884046e4fd67704dd; schedule SHA-256 7ec93189cdb22c2d4b3731492a4af9c4da60e6a82295bec07a448fc1108a8b9e; OPM Flow 2026.04; local CHDD 4544.521476075557 млн руб.; minimum observed active producer BHP 50.0 bara при требовании 50 atm = 50.6625 bara.
- **WHAT TO SAY:** «У нас зафиксированы freeze, schedule hash и локальный OPM replay. Но независимая проверка обнаружила, что local audit сравнил 50 bara с порогом 50 atm без конверсии. Поэтому статус прохождения этого ограничения — HOLD до повторной корректной проверки. Следующий шаг — сверить BHP, приложить receipt организатора и получить matching trajectories для причинного анализа».
- **MAX TIME:** 1:05
- **TRANSITION TO NEXT SLIDE:** «Спасибо; готовы разобрать кодовые границы, evidence и план проверки».
- **POSSIBLE JURY QUESTION:** «Значит local candidate не прошёл?» — «Доступные данные указывают на непрохождение порога в наблюдаемом активном ряду; сначала нужна unit-aware повторная проверка полного report. Мы не утверждаем PASS».

## Тайминг

35 + 50 + 65 + 65 + 60 + 80 + 65 секунд = **420 секунд (7:00)**.

## Запреты для спикера

Не говорить: global optimum; MAS uplift; high-fidelity/test-accurate surrogate; AIOS beats Classical; smaller spread proves universal stability; конкретная скважина вызвала экономическую разницу; local 4544.52 или historical 11919.93 равны organizer validation; все physical constraints PASS; organizer получил пакет без receipt.

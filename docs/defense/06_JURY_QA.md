# Вопросы жюри и короткие ответы

Ответы рассчитаны примерно на 20–40 секунд. При недостатке evidence прямо говорите UNKNOWN / UNVERIFIED.

## Зачем три агента, если оптимизатор всё считает?
«Задачи добычи и закачки имеют разные контексты и trade-offs; bounded planner roles формируют раздельные typed intents, Coordinator сводит их к общему scope. Финальные rates остаются у numerical optimizer. Это организация поиска, не доказанный источник NPV uplift».

## Это MAS или три prompt-а?
«Есть три role-scoped invocations, разные контексты и typed contracts; код строит conflict evidence и передаёт intents через compiler в численный pipeline. Число prompts не является метрикой качества, и мы не приписываем Coordinator безусловный veto».

## Как агенты общаются?
«Planner intents типизированы: scope, временное окно, action family, direction, priority и rationale. Coordination сравнивает scope/direction/budget, compiler строит SearchPlan. Финальные rates между агентами не передаются».

## Где global objective?
«CHDD/NPV — цель downstream candidate evaluation. Agents не считают экономику напрямую; numerical search создаёт candidates, provider даёт trajectory, Official CHDD adapter оценивает результат. Screening result остаётся подвержен surrogate error».

## Зачем LLM? Почему не optimizer без него?
«Optimizer может работать с offline typed MAS и deterministic defaults без внешнего LLM. Live LLM — гибкий planner scope и направления поиска; полезность именно этого слоя должна подтверждаться matched ablation, которого нет. Это архитектурная опция, не доказанная необходимость».

## Доказан ли MAS uplift?
«Нет. Нет matched A/B, где менялся бы только MAS при одинаковых optimizer, budget, seed и evaluation path. Нельзя выводить uplift из итогового CHDD».

## Насколько хорош surrogate? Где test set?
«Canonical artifact помечен provisional_pretrain, blind_metrics=null; split manifest рядом не найден. Записанные target metrics нельзя называть test accuracy или blind generalization. Следующий шаг — независимый split и high-fidelity top-K replay».

## Почему BHP MAE такой большой?
«Artifact сообщает MAE 30.851624 в raw target units; без полного split/unit contract нельзя трактовать его как accuracy. Для safety есть отдельная unit-aware trajectory validation. Кроме того, в финальном local audit обнаружено несоответствие bara/atm».

## Почему Classical лучше по CHDD?
«В сообщённых validation results Classical выше примерно на 8.5–9%. Schedule snapshots показывают разные granular per-well rates и injection allocation; surrogate error и search coverage — возможные факторы. Без matching trajectories и ablation это hypotheses, не причина, установленная экспериментом».

## Что конкретно потеряли по добыче?
«Matching trajectories из общего simulator run для обеих schedules нет. Можно сравнить CHDD и schedule setpoints, но нельзя вычислить cumulative oil/liquid/injection response. Точный production delta — UNVERIFIED».

## Почему не сделали continuous optimization?
«Основной путь — sparse hierarchical candidate search. DifferentialEvolution есть как optional utility, но defaults равны нулю и это не основной production path. Эффект continuous refinement надо измерить отдельным воспроизводимым экспериментом».

## Что даст ещё неделя?
«Сначала unit-aware BHP revalidation и organizer receipt, связанные с schedule hash. Затем matching AIOS/Classical trajectories, независимый blind split и targeted high-fidelity labels WellST. Это закроет главные evidence gaps».

## Почему не RL?
«RL требует устойчивых simulator interactions, достаточных high-fidelity episodes и надёжной reward/constraint handling. Эти предпосылки ограничены; bounded typed planning и numerical search были менее рискованным путём. Это не доказывает, что RL в принципе хуже».

## Что переносится на другое месторождение?
«Переиспользуются contracts, compiler, optimizer/provider boundaries и economics adapter. Well inventory, features, regions, simulator mapping, constraints, economics и surrogate data field-specific и требуют валидации. Zero-shot transfer не подтверждён».

## Сколько стоит один optimization cycle?
«Подтверждённой API цены или полного end-to-end benchmark в evidence нет. Local final OPM replay занял около 1007 секунд в dedicated container; это не цена ordinary surrogate search и не hardware-normalized benchmark. API cost — UNVERIFIED».

## Нужен ли интернет?
«Нет для offline typed MAS/core numerical path при локально доступных inputs и artifacts. Для live Polza нужны внешний API и ключ. Local LLM provider — архитектурная возможность, но production deployment не подтверждён».

## Что при LLM failure?
«Для некоторых LLM/config/validation errors runtime отбрасывает live intents и использует deterministic default/coverage-floor scope. Это отдельный exception fallback, не OfflineTypedMasRunner. Дальше pipeline продолжится, если его зависимости доступны».

## Что при missing pressure target?
«Отсутствующий metric должен быть UNKNOWN, а не автоматически PASS. Но fail-closed поведение всего promotion path можно утверждать только после проверки всех веток UNKNOWN. Final BHP case ещё требует unit-aware перепроверки».

## Как гарантируется safety?
«Есть schedule-level feasibility/repair и trajectory-level checks. OPM metric BHP в bara, поэтому порог atm требует conversion. Сейчас local audit сравнил 50.0 bara с 50.0 без conversion; мы не утверждаем, что final physical safety доказана».

## Чем AIOS отличается от optimizer wrapper?
«В коде есть role-scoped typed planning, coordination evidence, compiled search plan, bounded candidate generation, trajectory provider, constraints и organizer CHDD adapter. Но архитектура сама по себе не доказывает лучший CHDD: в этом validation Classical выше».

## Меньший OPM↔tNavigator spread доказывает стабильность?
«Нет. Только case-specific наблюдение: spread меньше в этих переданных validation values. Один case и две среды не доказывают универсальную точность или stability».

## 4544.52, 4666.4 и 11919.93 — почему разные?
«Это разные evidence surfaces: local pre-submission replay, organizer validation и historical pre-final R1 campaign. Отличаются candidate/config/environment/provenance; это не последовательные точки uplift».

## Был ли final packet загружен организатору?
«Local manifest говорит ready_to_upload. Receipt в просмотренном комплекте отсутствует, поэтому факт получения организатором — UNVERIFIED».

## Почему BHP ограничение под вопросом?
«Case задаёт минимум 50 atm, то есть 50.6625 bara. В OPM metric trajectory наблюдается active producer BHP 50.0 bara; прежний audit сравнил 50 и 50 без conversion. Нужен unit-aware повторный audit/replay, а не декларация PASS».

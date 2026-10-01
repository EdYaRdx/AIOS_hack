# MAS: фактическая архитектура и границы полномочий

## Кодовый срез

Проверены frozen branch на freeze 68fff03c2184c83cee5b165884046e4fd67704dd, MAS contracts, src/aios_track2/mas/live.py и src/aios_track2/runtime/optimize.py. Документ описывает реализацию, не идеализированную схему.

## Поток данных

Scenario/evidence → Production Planner intent + Injection Planner intent → coordination evidence / Coordinator invocation → scope-filtered typed intents → SearchPlanCompiler → typed SearchPlan → numerical optimizer → schedule-level constraints and repair → trajectory provider / trajectory constraints → Official CHDD.
→ Official CHDD.

Coordinator не задаёт финальные rates. SearchPlanCompiler передаёт optimizer структурированные разрешения поиска, а optimizer создаёт численные well controls.

## Роли и контексты

### Production Planner
Работает с bounded producer-oriented context. Формирует ProductionSearchIntent: well/region scope, временное окно, допустимые event types, направления и классы изменения, приоритеты, reason/confidence и exploration metadata. Финальных target rate на скважину контракт не содержит.

### Injection Planner
Работает с bounded injector/region context. Формирует InjectionSearchIntent аналогичного typed вида. Числовые rate recommendations в intent не являются командой управления и контракт не кодирует финальные controls.

### Coordinator
В live path вызывается отдельно от planner roles и получает typed intents обоих планировщиков, provider/evidence context и сведения о допустимости/конфликтах. Реальное число LLM requests может отличаться от трёх из-за retries, tools и optional review.

Coordination evidence может создать PlannerConflict, например при пересекающихся scopes, противоположных regional directions либо превышении общего well budget. Typed result несёт selected scope и acceptance/conflict metadata. Scope selection влияет на planner intents, которые compiler получит далее.

Важная оговорка: поля accepted/rejected IDs, conflict IDs и resolution summary фиксируют trace/decision metadata. Не следует утверждать, что каждое из них является исполняемым veto: downstream optimizer потребляет compiled SearchPlan, а не полную CoordinatorDecision как численную директиву.

## Live и offline

**Offline:** OfflineTypedMasRunner строит typed intents для трёх ролей без внешних LLM calls. Затем используется общий compile → numerical search → constraints → provider → CHDD path.

**Live:** при настроенном POLZA_API_KEY live agents через Polza возвращают typed intents. При выбранных ошибках LLM/config/validation runtime может отбросить эти intents и продолжить с deterministic default/coverage-floor scope. Этот exception fallback не следует называть запуском OfflineTypedMasRunner.

Совместимый local LLM можно архитектурно подключить через provider/transport, но отдельное production deployment таким образом не подтверждено.

## Что MAS делает и чего не делает

- Выбирает и ограничивает области, направления и семейства поиска.
- Передаёт структурированный intent в SearchPlanCompiler.
- Не рассчитывает физику пласта, official CHDD или итоговый NPV.
- Не выдаёт финальные дебиты скважин.
- Не гарантирует, что его решение улучшает NPV: matched A/B uplift evaluation отсутствует.

## Saved post-freeze search: не путать с финальным candidate

Отдельный post-freeze run использовал offline mode и маленький custom budget. В его evidence зафиксированы 15 challengers плюс baseline, 0 surrogate calls и 0 Official CHDD calls. Поэтому нельзя использовать эту запись как evidence, что AIOS scored/ranked candidate или что она породила CANDIDATE_SAFE.

## Рекомендуемый ответ на вопрос «Это MAS или три prompt-а?»

«Это три раздельные role-scoped typed invocations с отдельными зонами контекста и downstream coordination/compiler boundary. Техническое содержание здесь — не число prompts, а контракты, conflict evidence, ограничение полномочий и общий детерминированный численный путь. При этом мы не заявляем, что Coordinator обладает безусловным veto или что MAS сам по себе повышает NPV».

## Источники в repository

- src/aios_track2/mas/live.py
- typed ProductionSearchIntent / InjectionSearchIntent / CoordinatorDecision contracts
- src/aios_track2/runtime/optimize.py
- SearchPlanCompiler и compiler tests
- docs/decisions/ — принятые границы ответственности

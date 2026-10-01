# Многоагентная архитектура AIOS — файл для защиты

## Короткий ответ: да, архитектура агентской системы является центральной частью решения

Она не декоративная. В frozen runtime реализован отдельный planning layer с тремя ролями и обязательной typed boundary перед численным optimizer:

```
ScenarioAnalytics
   ├─> Production Planner
   └─> Injection Planner
            │
       typed intents
            │
        Coordinator
            │
   CoordinatorDecision
            │
   SearchPlanCompiler
            │
        SearchPlan
            │
 Numerical Optimizer
```

Repository evidence:
- `docs/mas-architecture.md`
- `docs/architecture.md`
- `docs/aios_architecture.md`
- `src/aios_track2/mas/`
- `src/aios_track2/runtime/search_plan.py`

---

# 1. Зачем MAS

У месторождения есть конфликтующие локальные задачи:
- producer-side: увеличить нефтяной отбор, но не разрушить BHP/pressure/field caps;
- injector-side: распределить ограниченную воду так, чтобы поддержать полезный reservoir response;
- field-side: максимизировать общий CHDD, а не сумму локальных «хороших» решений.

Поэтому мы разделили **planning authority** и **numerical authority**.

MAS отвечает:
> где, по каким скважинам и каким типом воздействия искать.

Numerical optimizer отвечает:
> какие конкретные rates войдут в candidate.

---

# 2. Production Planner

Контекст ограничен producer-side фактами.

Типовые решения:
- candidate producers;
- regions;
- rate direction;
- STOP/START intent;
- rate plateau change;
- exploration vs exploitation priority;
- scope/window.

Он **не пишет финальный rate**.

Пример:
```
intent:
  role = producer
  wells = [55, 66, 75]
  action_family = rate_plateau_change
  direction = down/up exploration
  window = 6 months
  priority = medium
```

Дальше это лишь запрос в SearchPlanCompiler.

---

# 3. Injection Planner

Работает отдельно с injector-side context.

Основной предметный конфликт:
- вода ограничена 600 m³/day;
- одинаковая field injection не означает одинаковый reservoir effect;
- injectors отличаются приёмистостью, связностью и фактическим откликом producers.

Intent может включать:
- какие injectors/regions исследовать;
- rate up / rate down / STOP / START;
- regional redistribution;
- pressure-support oriented scope.

Опять же: agent не выдаёт authoritative RATE.

---

# 4. Coordinator

Coordinator получает оба typed intent.

Задачи:
1. сопоставить scopes;
2. зафиксировать конфликты;
3. не дать локальному producer/injector решению стать глобальным решением без согласования;
4. сформировать `CoordinatorDecision`;
5. передать decision в SearchPlanCompiler.

Пример конфликта:
- Production Planner хочет поднять отбор в регионе A;
- Injection Planner сообщает, что water budget и pressure support там уже tight;
- Coordinator не «считает физику», а ограничивает допустимый search intent: например, разрешает поднятие producer rates только вместе с поиском injector redistribution.

---

# 5. SearchPlanCompiler — обязательная safety boundary

Это одна из самых важных деталей защиты.

LLM output никогда не попадает напрямую в schedule.

Compiler проверяет:
- scenario identity;
- horizon;
- roles;
- well ids;
- supported action families;
- windows;
- regional scope;
- budgets/provenance.

Output:
`typed executable SearchPlan`.

Если план неисполняем, runtime может применить bounded deterministic fallback; второй «творческий» LLM вызов не используется для обхода ограничений.

---

# 6. Чего агенты НЕ могут делать

| Действие | MAS |
|---|---|
| Выбрать wells/regions для поиска | Да |
| Выбрать direction / action family | Да |
| Задать search priority | Да |
| Задать финальные numeric rates | **Нет** |
| Создать authoritative Candidate напрямую | **Нет** |
| Предсказать reservoir trajectory вне provider | **Нет** |
| Посчитать CHDD | **Нет** |
| Обойти ConstraintEngine | **Нет** |
| Назначить final winner | **Нет** |

Это наша основная safety-story.

---

# 7. Live и offline режим

```
POLZA_API_KEY present
→ live role prompts
→ typed planner outputs
→ Coordinator
→ SearchPlan

POLZA_API_KEY absent
→ deterministic offline typed planners
→ Coordinator
→ SearchPlan
```

Дальнейший numerical pipeline одинаков.

Если live provider недоступен:
- фиксируется `LIVE_FAILED`;
- фиксируется `OFFLINE_FALLBACK`;
- fallback не маскируется как live success.

---

# 8. Как локальные решения согласуются с глобальным CHDD

Это прямой критерий жюри.

Связь:

```
local typed intents
      ↓
bounded SearchPlan
      ↓
candidate controls
      ↓
ConstraintEngine
      ↓
predicted field trajectory
      ↓
Official CHDD
      ↓
global ranking
```

То есть агент не получает «награду» за локальное увеличение rate. Candidate выигрывает только если после field-level response и economics его **общий CHDD** выше и он допустим.

---

# 9. Почему это лучше unrestricted LLM

Unrestricted LLM может:
- галлюцинировать units;
- дать несуществующую well;
- нарушить cap;
- смешать producer/injector roles;
- оптимизировать локальный дебит вместо field economics.

Typed MAS ограничивает LLM семантической ролью planner-а.

Формулировка:
> Мы используем LLM там, где полезен reasoning по пространству действий, но не там, где нужна численная или физическая достоверность.

---

# 10. Что нельзя преувеличивать

Evidence подтверждает:
- роли реально реализованы;
- typed traces есть;
- live/offline modes есть;
- SearchPlanCompiler обязателен.

Evidence **не подтверждает**, что MAS ON сам по себе дал лучший CHDD, чем MAS OFF.

Корректно:
> MAS — функциональный planning/orchestration layer.

Некорректно:
> «Агенты дали +X% к NPV».

---

# 11. Слайд архитектуры MAS

Использовать:

```
        Field / Scenario Analytics
             /             \
            v               v
  Production Planner   Injection Planner
            \               /
             \ typed intents
                  v
              Coordinator
                  |
       conflict resolution /
         bounded decision
                  |
          SearchPlanCompiler
                  |
              SearchPlan
                  |
      Sparse Numerical Optimizer
                  |
        Constraints + WellST
                  |
            Official CHDD
```

Подпись:
**LLM controls the search intent, not the wells.**

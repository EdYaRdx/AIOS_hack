# AIOS Track 2 — техническое досье для финальной защиты

> Команда: **ROMASHKA_misis_guap_udgu_izhgtu**  
> Трек: **02 / Model Z / нейросетевые surrogate-модели**  
> Репозиторий: `EdYaRdx/AIOS_hack`  
> Freeze commit: `68fff03c2184c83cee5b165884046e4fd67704dd`  
> Назначение документа: единая техническая база для 7-минутной защиты, презентации, PDF-описания и ответов жюри.

---

## 0. Главное: какой должна быть история защиты

Защиту нельзя строить как рассказ «мы сделали LLM-агентов и нейросеть». Сильнее и точнее звучит следующая инженерная история:

> Мы построили **иерархическую систему оптимизации управления месторождением**, в которой:
>
> 1. MAS отвечает за область и направление поиска;
> 2. численный optimizer отвечает за конкретные управляющие воздействия;
> 3. ConstraintEngine не даёт агентам и optimizer нарушать технологические ограничения;
> 4. surrogate-модель быстро прогнозирует траектории и сокращает число дорогих физических расчётов;
> 5. Official CHDD остаётся единым экономическим критерием;
> 6. лучший кандидат отдельно проверяется high-fidelity симулятором и выпускается как `wells_schedule.inc`;
> 7. весь путь имеет provenance, hashes, diagnostics и воспроизводимый Docker/runtime.

Это соответствует фактической архитектуре проекта и одновременно отвечает требованиям финала: архитектура AIOS, surrogate, согласование локальных решений с глобальным ЧДД, ограничения, воспроизводимость, масштабируемость и работа в закрытом контуре.

---

# 1. Что требуют организаторы на защите

По памятке финалистов:

- 7 минут — выступление;
- 5 минут — вопросы;
- на титуле должны быть **официальные ЧДД из опубликованного общего рейтинга** по OPM Flow и tNavigator;
- обязательно показать постановку задачи;
- путь к решению и отказ от альтернатив;
- архитектуру AIOS и роли агентов;
- для Track 2 — архитектуру surrogate, данные, обучение и метрики;
- сравнение с классическим сценарием;
- нефтяное объяснение отличий;
- эффект по ЧДД, добыче и закачке;
- преимущества перед классическими методами;
- воспроизводимость;
- масштабируемость;
- закрытый контур;
- объяснение решения хотя бы по одной конкретной скважине.

В PDF дополнительно должны быть технические детали, инструкция запуска, требования к оборудованию, время получения `wells_schedule.inc`, commit hash и список источников.

### Что оценивает жюри

Не только итоговый ЧДД. Отдельно оцениваются:

- логика агентов;
- согласование локальных решений с глобальной целью;
- учёт дебитов, приёмистости и инфраструктуры;
- применимость к AIOS;
- отличие от классического сценария;
- объяснимость по конкретной скважине;
- закрытый контур;
- масштабируемость;
- обоснованность surrogate и алгоритмов;
- стабильность и воспроизводимость.

Следовательно, третье место по ЧДД не делает защиту слабой автоматически. Архитектурная и инженерная часть имеет отдельный вес.

---

# 2. Официальный результат команды и benchmark

## 2.1. Официальный опубликованный результат команды

По опубликованному организаторами рейтингу Track 2:

| Метрика | ROMASHKA |
|---|---:|
| OPM Flow | **4666.4 млн ₽** |
| tNavigator | **4678.4 млн ₽** |
| Место в Track 2 | **3** |

Именно эти числа должны быть на титульном слайде, а не локальный replay.

## 2.2. Классическое решение организаторов

По официальному сообщению организаторов:

| Метрика | Classical Model Z |
|---|---:|
| OPM Flow | **5102.7 млн ₽** |
| tNavigator | **5141.3 млн ₽** |

Разрыв:

| Симулятор | ROMASHKA | Classical | Разница | Относительно classical |
|---|---:|---:|---:|---:|
| OPM Flow | 4666.4 | 5102.7 | **-436.3 млн ₽** | **-8.55%** |
| tNavigator | 4678.4 | 5141.3 | **-462.9 млн ₽** | **-9.00%** |

### Дополнительное наблюдение: перенос между симуляторами

У нашего решения:

- `|4678.4 - 4666.4| = 12.0 млн ₽`;
- расхождение относительно среднего двух симуляторов ≈ **0.257%**.

У классического решения:

- `|5141.3 - 5102.7| = 38.6 млн ₽`;
- расхождение относительно среднего ≈ **0.754%**.

Корректная формулировка на защите:

> Наше решение уступило classical по абсолютному ЧДД, но показало меньший разброс между OPM Flow и tNavigator на опубликованной валидации. Это не доказывает универсальную физическую устойчивость, но показывает хорошую переносимость конкретного управляющего графика между двумя независимыми симуляторами.

Не говорить «мы лучше classical» по этому признаку. Говорить «меньшее межсимуляторное расхождение».

---

# 3. Формальная постановка задачи

## 3.1. Объект

Месторождение Model Z.

В canonical runtime система работает с:

- **103 скважинами**;
- горизонтом управления **224 месяца**;
- периодом управления:
  - start inclusive: `2007-01-01`;
  - end exclusive: `2025-09-01`;
  - последняя управляющая дата: `2025-08-01`.

Исходное описание кейса организаторов говорит примерно о 80 работающих на старте скважинах: 57 добывающих и 23 нагнетательных. Runtime при этом хранит полный фонд 103 скважин и их состояния.

## 3.2. Управляющие переменные

Система умеет работать со следующими типами управляющих воздействий:

- изменение rate;
- STOP;
- START, если существует предыдущий известный активный режим;
- региональное масштабирование;
- раздельное масштабирование producer/injector;
- bounded per-well rate correction;
- producer → injector conversion как отдельная настраиваемая операция.

В production-пути действия представлены typed contracts, а не свободным текстом LLM.

## 3.3. Целевая функция

Цель — максимизация Official CHDD / NPV.

В проекте economics не вычисляется LLM или surrogate напрямую. Используется preserved organizer implementation через `OfficialChddAdapter`.

Упрощённая экономическая логика:

```text
trajectory
-> oil revenue
-> deductions
-> oil/liquid/injection OPEX
-> active well / ESP / start-stop / conversion costs
-> property tax
-> profit tax
-> free cash flow
-> discounting by WACC
-> CHDD
```

Ключевые параметры, зафиксированные organizer implementation:

- oil price — 28 000 RUB/t;
- deductions — 19 600 RUB/t;
- oil OPEX — 40 RUB/t;
- liquid OPEX — 100 RUB/m3;
- injection OPEX — 30 RUB/m3;
- profit tax — 25%;
- property tax — 2.2%;
- WACC — 10%.

## 3.4. Финальные ограничения Track 2

Runtime profile: `aios-2026-track2-final-v1`.

Hard/operational constraints:

- water injection ≤ **600 m3/day**;
- liquid production ≤ **600 m3/day**;
- average reservoir pressure ≥ **108**;
- producer BHP ≥ **50**;
- injector BHP ≤ **300**;
- 16 обязательных repair windows;
- только AIOS management period в финальном output;
- history до 2007 используется как context/initialization, но не должна попадать в submitted control economics.

Preference:

- trailing 3-month compensation ratio 0.85…1.15 — ranking preference / warning, а не выдуманный hard reject.

---

# 4. Архитектура AIOS

Фактический production flow:

```text
Organizer input / history
        |
        v
OptimizationScenario / frozen FieldState
        |
        v
MAS ON/OFF
  | Production Planner
  | Injection Planner
  | Coordinator
        |
        v
typed intents
        |
        v
SearchPlanCompiler
        |
        v
Sparse hierarchical optimizer
        |
        v
ConstraintEngine
        |
        v
TrajectoryProvider / WellST surrogate
        |
        v
TrajectoryValidator
        |
        v
TrajectoryConstraintEngine
        |
        v
CandidateEvaluator
        |
        v
OfficialChddAdapter
        |
        v
ranking / top-K
        |
        v
ModelZScheduleWriter
        |
        +--> run_report / trace / diagnostics
        |
        +--> wells_schedule.inc

Отдельная high-fidelity lane:
selected candidate
        |
        v
Strict OPM Flow
        |
        v
physical constraints
        |
        v
Official CHDD
```

### Почему это сильная архитектурная сторона

Компоненты разделены по authority:

| Компонент | За что отвечает | Чего не делает |
|---|---|---|
| MAS / LLM | scope, priorities, strategy, coordination | не пишет финальные rate |
| SearchPlanCompiler | превращает intent в безопасный executable SearchPlan | не симулирует |
| Optimizer | создаёт конкретные controls | не является physical truth |
| ConstraintEngine | feasibility и deterministic repairs | не оптимизирует экономику |
| Surrogate | прогноз trajectory | не выбирает winner |
| TrajectoryValidator | schema/units/provenance | не «лечит» молча плохой output |
| OfficialChddAdapter | экономика и ranking | не прогнозирует физику |
| Strict OPM lane | high-fidelity replay | не является normal search loop |
| ScheduleWriter | `wells_schedule.inc` + parse-back | не подтверждает physics |

Это важно для жюри: LLM не получил право «галлюцинировать» управляющий график.

---

# 5. Многоагентная система

## 5.1. Роли

### Production Planner

Работает только с producer-scoped context.

Формирует bounded intent:

- какие producers/regions исследовать;
- стоит ли повышать или снижать отбор;
- какие action families использовать;
- приоритет exploitation/exploration.

### Injection Planner

Работает с injector-scoped context.

Формирует bounded intent:

- где перераспределить ограниченный фонд воды;
- какие injectors/regions исследовать;
- increase/decrease/stop/start intent;
- приоритеты поддержки давления.

### Coordinator

Получает оба typed intent.

Задачи:

- найти конфликты;
- согласовать production и injection direction;
- ограничить scope;
- собрать typed `CoordinatorDecision`;
- передать решение в `SearchPlanCompiler`.

## 5.2. Почему LLM здесь не numerical authority

LLM может выбирать:

- область;
- скважины;
- роли;
- direction;
- intent class;
- приоритет;
- exploration/exploitation.

LLM не может:

- назначить authoritative rate;
- создать final Candidate напрямую;
- генерировать physical trajectory;
- вызвать CHDD напрямую;
- обойти constraints;
- выбрать final schedule.

Это ключевой ответ на вопрос «зачем агенты, если всё считает optimizer?»:

> Агенты сужают и структурируют пространство поиска на языке предметной области. Численно опасная часть остаётся детерминированной. Это позволяет добавлять эксплуатационный контекст и reasoning, не передавая LLM физическую и экономическую authority.

## 5.3. Два режима MAS

```text
POLZA_API_KEY отсутствует
-> offline typed planners
-> Coordinator
-> SearchPlan

POLZA_API_KEY есть
-> live LLM planners через Polza
-> Coordinator
-> SearchPlan
```

Numerical pipeline после SearchPlan одинаковый.

Если live LLM падает, runtime честно фиксирует fallback, а не маскирует его как успешный live-run.

### Важная граница claim

Текущие evidence подтверждают, что MAS работает и трассируется.

Но controlled evidence не доказал, что MAS ON сам по себе даёт лучший ЧДД, чем MAS OFF.

На защите это лучше подавать как инженерное преимущество архитектуры, а не как «агенты дали +X%».

---

# 6. Численный optimizer

Основной путь использует:

- `HierarchicalCandidateGenerator`;
- `BeamSearchOptimizer`;
- `DifferentialEvolution` как детерминированную continuous utility;
- bounded budgets;
- deduplication;
- typed search events;
- historical priors только как ordering evidence.

## 6.1. Иерархический action space

Candidate generator умеет строить:

- STOP;
- START;
- producer → injector;
- regional scale;
- producer-regional scale;
- injector-regional scale;
- rate plateau change.

Профили rate deltas:

| Профиль | Producers | Injectors |
|---|---|---|
| conservative | ±5 | ±5, ±10 |
| normal | ±5, ±10 | ±5, ±10, ±15, ±20 |
| wide | ±5, ±10 | ±5, ±10, ±15, ±20, ±25 |

Исторические изменения используются как priors и ordering, но не превращаются в physical constraints.

## 6.2. Coverage floor

Даже если MAS выдаёт слишком узкий или плохой scope, production path старается сохранить базовое исследование:

- STOP;
- RATE DOWN;
- RATE UP.

Это safety net.

## 6.3. Почему не MARL

В проекте сознательно не использован MARL как critical numerical engine.

Причина защиты:

- ограниченный срок и недостаток high-fidelity labels;
- сложная credit assignment;
- риск обучить policy на surrogate bias;
- сложно доказать reproducibility;
- сложнее отделить физическую truth от learned policy.

Вместо этого выбран гибрид:

> LLM/agents для planning + deterministic sparse optimization + surrogate screening + simulator validation.

Это проще проверять и легче защищать перед техническим жюри.

---

# 7. Surrogate-модель WellST-v1

## 7.1. Artifact

```text
artifact_id           = wellst-v1-ec95df7f7c95
architecture          = WellST-v1
fidelity              = provisional_pretrain
seed                  = 42
dataset_version       = model-z-opm-reconciled-plus-pilot-20260902-unique01-04
```

## 7.2. Размерности модели

Model config:

- wells: 103;
- static features: 17;
- initial features: 8;
- control features: 7;
- target features: 8;
- well embedding: 24;
- static hidden: 48;
- control hidden: 48;
- hidden: 128;
- GRU block 1: 1 layer;
- GRU block 2: 1 layer;
- dropout: 0.05;
- mixer: `set`;
- prediction mode: `absolute`.

## 7.3. Входные признаки

Initial features:

- `is_producer`;
- `is_injector`;
- `is_shut`;
- `wlpr`;
- `womr`;
- `wwir`;
- `bhp`;
- `thp`.

Control features:

- target rate;
- producer/injector/shut flags;
- rate delta;
- mode changed;
- months since change.

Runtime также умеет строить расширенные derived control features, но artifact contract canonical v1 использует фиксированный набор.

## 7.4. Targets

Модель предсказывает:

- `wlpr`;
- `womr`;
- `wwir`;
- `bhp`;
- `thp`;
- `monthly_liquid`;
- `monthly_oil`;
- `monthly_injection`.

## 7.5. Training/evidence

Artifact metadata:

- best epoch: **92**;
- best validation loss: **420.8995**;
- valid points: **46 350**;
- scenario count in metrics: **2**;
- precision: **bf16**;
- training device: CUDA.

Per-target MAE:

| Target | MAE |
|---|---:|
| WLPR | 2.5286 |
| WOMR | 1.4946 |
| WWIR | 7.5842 |
| BHP | 30.8516 |
| THP | 24.0775 |
| monthly liquid | 33.1840 |
| monthly oil | 28.5405 |
| monthly injection | 39.0242 |

Field aggregate MAE:

- injection: 1162.07;
- liquid: 928.31;
- oil: 553.48.

Final cumulative MAE:

- injection: 5864.83;
- liquid: 2877.27;
- oil: 2122.27.

## 7.6. Что честно сказать про модель

Сильная формулировка:

> WellST используется как fast trajectory surrogate для screening и acquisition, а не как замена final simulator truth.

Ограничение:

- metrics artifact не разделяет корректно train/development/test в форме, достаточной для сильного generalization claim;
- blind metrics отсутствуют;
- fidelity — `provisional_pretrain`;
- high-fidelity top-K status — not_run.

Не говорить:

- «точность surrogate доказана»;
- «модель полностью заменяет OPM»;
- «MAE на тесте X», если split не подтверждён.

---

# 8. Constraint / safety layer

Система различает:

- `known`;
- `unknown`;
- `not_applicable`.

Это важная инженерная особенность.

Если параметр organizer не известен, система не подставляет выдуманное число.

## 8.1. Два уровня constraints

### До trajectory

`ConstraintEngine`:

- проверяет control schedule;
- применяет только аудированные repairs;
- блокирует известные hard violations;
- накладывает repair windows после предложения агента/optimizer.

### После trajectory

`TrajectoryConstraintEngine`:

- проверяет field injection;
- liquid production;
- producer/injector BHP;
- pressure;
- compensation diagnostics;
- прочие известные trajectory-level constraints.

При hard violation Official CHDD не должен использоваться для promotion.

---

# 9. Official CHDD

`OfficialChddAdapter` — один экономический authority.

Это важно по двум причинам:

1. baseline и candidate оцениваются одной методикой;
2. LLM/surrogate не могут «подкрутить» objective.

Pipeline:

```text
Trajectory
-> CHDD-compatible rows
-> normalization / negative-row handling
-> monthly economics
-> annual profit-tax allocation
-> discounted FCF
-> CHDD
```

Current implementation label:

`7.0.2-negative-row-filter`.

---

# 10. Physical verification / Strict OPM

Нормальный runtime search не запускает OPM на каждый вариант.

High-fidelity lane:

```text
candidate.inc
-> compatibility preparation
-> OPM Flow 2026.04
-> SMSPEC / UNSMRY
-> physical trajectory
-> physical constraints
-> Official CHDD
```

Это позволяет:

- быстро исследовать много вариантов surrogate-моделью;
- тратить дорогой simulator только на shortlist;
- не смешивать predicted и physical evidence.

---

# 11. Финальный submitted candidate

Final candidate:

`CANDIDATE_SAFE`.

SHA-256:

`7ec93189cdb22c2d4b3731492a4af9c4da60e6a82295bec07a448fc1108a8b9e`.

Локальный strict replay перед отправкой:

```text
fidelity = organizer_converted_final_case_strict_opm
Flow      = 2026.04
simulation_pass = true
local Official CHDD = 4544.521476075557 M RUB
```

Management:

- 224 месяца;
- historical control rows = 0;
- AIOS-only = true.

Physical gates:

- max water injection = **598.5363 m3/day** ≤ 600;
- max liquid production = **447.3816 m3/day** ≤ 600;
- active producer minimum WBHP = **50.0 BARSA**;
- max injector WBHP = **300.0 BARSA**;
- min FPR = **109.5117 BARSA**;
- 16/16 repair windows — PASS.

Важно:

> На защите headline — не локальные 4544.52, а опубликованные организаторами 4666.4 / 4678.4. Локальные 4544.52 показываются только как pre-submission physical verification evidence.

Разница local → organizer OPM:

- +121.88 млн ₽;
- ≈ +2.68%.

Её нельзя объяснять одной причиной без organizer raw trajectory. Можно сказать: validation environment дал иной absolute result, поэтому organizer published score является authoritative для финальной защиты.

---

# 12. Что показал отбор: ранний физический эксперимент

До финальных ограничений был найден reference:

`R1-W6-RATE195` — injector 6, RATE 195.

Local strict OPM:

- baseline: 11773.9482;
- candidate: 11919.9287;
- delta: +145.9806 млн ₽;
- uplift: +1.23986%;
- 2/2 reproductions;
- absolute difference 0.0.

Но этот график не учитывал финальный repair well 6 2009-12-01 → 2010-04-01 и поэтому не является submitted result.

Зачем это показывать:

- как evidence того, что pipeline способен находить физически положительные control neighbourhoods;
- как пример, почему нельзя hardcode-ить удачную скважину/режим;
- как мотивацию coverage-first и physical-verification lane.

Не использовать этот uplift как финальный результат хакатона.

---

# 13. Сравнение с классическим сценарием

Это один из обязательных и потенциально самых сильных слайдов.

## 13.1. Главное отличие в философии

### Classical

Классический reference представляет собой детально настроенный well-by-well управляющий график с большим количеством индивидуальных, непрерывных значений rates и переключений.

### AIOS

Наш final SAFE формировался через:

- bounded action space;
- discrete/hierarchical candidate generation;
- hard constraint repairs;
- surrogate screening;
- safety-first shortlist;
- strict physical verification.

То есть AIOS не просто «оптимизирует числа», а строит автоматизируемый decision pipeline.

## 13.2. Реальные различия из двух `.inc`

Ниже — schedule-level команды. Это **setpoints**, не фактические simulator rates.

### Срез 01.01.2007

Classical:

- WCONPROD:
  - 73 producer commands;
  - 59 OPEN;
  - 14 SHUT;
  - сумма LRAT setpoints ≈ **406.842 m3/day**.
- WCONINJE:
  - 13 injectors;
  - суммарный RATE = **595 m3/day**.

AIOS SAFE:

- WCONPROD block:
  - 60 OPEN producer commands;
  - сумма LRAT setpoints = **600 m3/day**;
  - после этого отдельный WELOPEN block закрывает часть фонда.
- WCONINJE:
  - 13 injectors;
  - суммарный RATE = **550 m3/day**.

### Срез 01.01.2010

Classical:

- producer commands:
  - 61 OPEN;
  - 8 SHUT;
  - sum LRAT ≈ **541.020 m3/day**;
- injector commands:
  - 20 OPEN;
  - 1 SHUT;
  - total injection ≈ **595 m3/day**.

AIOS SAFE:

- producer setpoint sum ≈ **600 m3/day**;
- injector setpoint sum = **600 m3/day**.

### Что это показывает

Классическое решение не сводится к правилу «всегда дави оба field cap до 600».

Оно:

- selectively shuts wells;
- меняет rates по скважинам;
- использует дифференцированное распределение воды;
- задаёт много непрерывных well-specific rates;
- меняет active fund во времени.

AIOS SAFE чаще использует более грубую сетку и safety-driven scaling.

Это важная техническая причина возможного gap по ЧДД.

---

# 14. Конкретный пример: injector well 6

На 01.01.2007:

- classical: well 6 injection RATE = **79.256559 m3/day**;
- AIOS SAFE: well 6 injection RATE = **10 m3/day**.

При этом общий water budget ограничен 600 m3/day.

То есть вопрос — не только «сколько воды закачать», а **куда именно распределить ограниченную воду**.

Это сильная нефтяная формулировка:

> Для одинакового field cap экономический эффект определяется spatial placement injection. Нагнетательные скважины неодинаково поддерживают pressure и oil displacement. Classical и AIOS распределили один и тот же ограниченный ресурс очень по-разному.

Однако причинно утверждать, что именно low rate well 6 дал весь проигрыш, нельзя без matched simulator ablation.

Для защиты лучше сделать отдельный UI/demo view:

```text
Well 6
Role: injector
Classical 01.2007: 79.26
AIOS 01.2007: 10.00
Field injection:
Classical = 595
AIOS = 550

Reasoning:
- bounded search;
- final repairs;
- allocation chosen as part of global plan;
- strict caps preserved.
```

И добавить trace агента / optimizer provenance, если он доступен.

---

# 15. Почему classical получил выше ЧДД

Это надо отвечать спокойно и технически.

## 15.1. Главное наблюдаемое отличие — continuous fine-grained controls

В classical много rates вида:

- 79.256559;
- 40.778055;
- 106.001051;
- 12.571445;
- и т.д.

В AIOS SAFE заметны квантизованные/масштабированные уровни:

- 2.6667;
- 8;
- 13.3333;
- 18.6667;
- 20;
- 30;
- 60;
- 80;
- 100.

Это означает, что final search space AIOS был существенно грубее continuous optimum.

### Defense wording

> На финальном этапе мы оптимизировали прежде всего гарантированную допустимость и воспроизводимость, поэтому финальный candidate использовал ограниченный набор структурированных воздействий. Classical reference имеет более тонкую well-level настройку. Это одна из главных точек для следующей итерации: после surrogate screening выполнять local continuous refinement уже вокруг физически перспективного shortlist.

## 15.2. Early injection under-utilization

На 01.01.2007:

- classical injection setpoint = 595;
- AIOS = 550.

При WACC 10% ранний дополнительный oil response экономически весит сильнее позднего.

Нельзя говорить «+45 m3/day воды гарантированно дали бы больший CHDD».

Можно говорить:

> AIOS оставлял часть injection budget неиспользованной в начале горизонта, тогда как classical почти полностью использовал доступную воду. При прочих равных это могло уменьшить раннюю pressure support и discounted oil cash flow. Для причинного подтверждения нужен matched replay.

## 15.3. Наш candidate был safety-first

Финальный кандидат проходил:

- repair overlay;
- exact AIOS period;
- injection/liquid caps;
- producer/injector BHP;
- pressure gate;
- strict simulator;
- schedule/CHDD hash binding.

При неидеальном surrogate это разумный strategy для гарантированного прохода validation, но он уменьшает агрессивность optimization.

## 15.4. Surrogate fidelity

WellST-v1 был `provisional_pretrain`.

Metrics показывали полезность для screening, но не достаточную точность для того, чтобы использовать surrogate как winner oracle.

Особенно высока ошибка BHP и aggregate quantities.

Следствие:

> system architecture правильно отделяет surrogate acquisition от final physical truth, но при ограниченном времени это означает, что expensive OPM exploration был слишком узким.

## 15.5. Search budget / shortlist был слишком мал

В final stage физически проверялось очень мало разнообразных кандидатов.

SAFE победил среди проверенного shortlist, но это не означает global optimum.

Сильная честная формулировка:

> Мы доказали physical validity выбранного schedule, но не исчерпали continuous control space. Classical benchmark показывает, что оставался дополнительный economic headroom.

---

# 16. Где AIOS лучше классического подхода, несмотря на меньший ЧДД

Нужно разделить «лучше по NPV» и «лучше как операционная AIOS-система».

По NPV classical лучше на этом кейсе.

Но у AIOS есть инженерные преимущества:

## 16.1. Автоматическая адаптация к новым ограничениям

Новый repair window, новый field cap или shut well можно внести в constraint profile.

После этого:

- MAS перестраивает scope;
- optimizer генерирует новые варианты;
- constraint layer автоматически repair/reject;
- surrogate быстро пересчитывает shortlist.

Classical well-by-well schedule в общем случае требует повторной ручной/численной оптимизации.

## 16.2. Стоимость поиска

Classical high-fidelity optimization требует многократных simulator runs.

Track 2 architecture:

```text
many candidates
-> cheap surrogate screening
-> small shortlist
-> expensive simulator only for finalists
```

Это ключевое преимущество при масштабировании.

## 16.3. Auditability

Каждый run сохраняет:

- run id;
- SearchPlan;
- MAS trace;
- candidate diagnostics;
- constraints;
- provider identity;
- artifact hash;
- seed;
- schedule hash;
- CHDD basis;
- `wells_schedule.inc`.

## 16.4. Fail-closed behavior

Если:

- artifact отсутствует;
- schema не совпадает;
- pressure недоступно;
- hash не совпадает;
- trajectory некорректна;

система не должна молча объявлять candidate final-ready.

## 16.5. Closed-loop / closed-contour deployment

Core runtime работает:

- в Docker;
- без внешнего LLM;
- с offline typed MAS;
- с local surrogate;
- с local economics.

Polza нужен только для live LLM planning и может быть заменён локально развёрнутой compatible LLM.

---

# 17. Масштабируемость

## Что переносится

- domain model;
- typed MAS contracts;
- SearchPlanCompiler;
- hierarchical optimizer;
- ConstraintEngine;
- TrajectoryProvider interface;
- Official/economic adapter interface;
- runtime/API/UI;
- provenance;
- Docker.

## Что специфично для месторождения

- well inventory;
- static features;
- region mapping;
- initial state;
- training dataset;
- surrogate weights;
- economic assumptions;
- constraints profile.

## Что нужно сделать для нового месторождения

1. импортировать новый well inventory;
2. сформировать state/features;
3. переобучить/дообучить surrogate;
4. описать constraints/economics;
5. выполнить acceptance tests;
6. calibrate shortlist against high-fidelity simulator.

---

# 18. Воспроизводимость

Проект использует:

- freeze commit;
- SHA-256 для artifacts и schedules;
- seed 42 для canonical surrogate;
- pinned OPM Flow 2026.04;
- Docker;
- machine-readable manifests;
- exact schedule ↔ CHDD binding;
- parse-back validation;
- tests;
- diagnostics.

Для локального final candidate:

- candidate SHA:
  `7ec93189cdb22c2d4b3731492a4af9c4da60e6a82295bec07a448fc1108a8b9e`;
- organizer converted base SHA:
  `23e7379dedf71164e6821401eea4ccbc98184fe1c859cc9390355e1e08d7da6f`;
- freeze SHA:
  `68fff03c2184c83cee5b165884046e4fd67704dd`.

---

# 19. Закрытый контур

### Минимальный runtime

```powershell
docker compose up --build
```

UI:

`http://127.0.0.1:8000`

Без внешнего API продолжают работать:

- UI/API;
- offline typed MAS;
- canonical surrogate;
- optimizer;
- constraints;
- Official CHDD;
- schedule generation.

### Live LLM

Optional:

`POLZA_API_KEY`.

В production closed environment вместо Polza можно поднять локальную open-weight LLM за совместимым transport layer.

### На защите не обещать точные hardware requirements без замера

Можно показать training provenance artifact:

- Python 3.12.10;
- torch 2.9.1+cu128;
- RTX 5070;
- CUDA 12.8.

Но inference/server requirements лучше отдельно измерить сегодня и записать реальные CPU/RAM/GPU/runtime.

---

# 20. Что обязательно показать в UI

Жюри прямо требует объяснение по конкретной скважине.

Рекомендуемый demo flow:

1. **Overview**
   - официальный результат;
   - current scenario;
   - 103 wells / 224 months;
   - pipeline.

2. **Optimization**
   - scenario;
   - MAS ON/OFF;
   - provider;
   - search preset;
   - budget / width;
   - readiness checks.

3. **MAS trace**
   - Production Planner intent;
   - Injection Planner intent;
   - conflict;
   - Coordinator decision;
   - compiled SearchPlan.

4. **Candidate explorer**
   - baseline;
   - top candidates;
   - changed wells;
   - predicted CHDD;
   - constraint status;
   - provenance.

5. **Well explanation**
   - одна concrete well;
   - previous control;
   - proposed control;
   - why it was in search scope;
   - effect on field injection/production;
   - constraint impact;
   - ranking/economic impact.

6. **Physical verification**
   - strict replay;
   - gates;
   - schedule hash;
   - physical CHDD;
   - simulator.

7. **Classical comparison**
   - OPM/tNav;
   - schedule-level difference;
   - selected well comparison;
   - chart production/injection/oil if we calculate it tonight.

8. **Download**
   - exact `wells_schedule.inc`.

---

# 21. Рекомендуемые основные слайды на 7 минут

## Слайд 1 — Результат

- team / Track 2;
- **4666.4 OPM**;
- **4678.4 tNavigator**;
- 3-е место;
- one-line architecture.

Фраза:

> Мы построили гибридную AIOS: агенты управляют областью поиска, surrogate ускоряет physical screening, а final controls и экономика остаются детерминированными и проверяемыми.

## Слайд 2 — Формальная задача

- 103 wells;
- 224 months;
- objective CHDD;
- controls;
- constraints.

## Слайд 3 — Архитектура

Большая pipeline diagram.

Главный message:

> LLM не управляет скважиной напрямую.

## Слайд 4 — MAS + optimizer

- 3 agents;
- typed intents;
- SearchPlanCompiler;
- sparse hierarchical search;
- constraint layer.

## Слайд 5 — Surrogate

- WellST-v1;
- architecture;
- features/targets;
- metrics;
- predicted ≠ physical.

## Слайд 6 — Classical vs AIOS

Таблица:

| | AIOS | Classical |
|---|---:|---:|
| OPM | 4666.4 | 5102.7 |
| tNav | 4678.4 | 5141.3 |
| OPM–tNav spread | 12.0 | 38.6 |
| Jan-2007 injection setpoint | 550 | 595 |
| Control style | bounded / quantized | fine-grained continuous |

Под таблицей:

- classical выше по CHDD;
- AIOS более conservative/safety-driven;
- главные gaps: surrogate fidelity, continuous refinement, physical search budget.

## Слайд 7 — Что даёт AIOS как система

- adaptation;
- cost of optimization;
- auditability;
- closed contour;
- scalable architecture;
- exact artifacts.

Финальная фраза:

> На этом validation case classical лучше по NPV. Наша работа показывает production-like AIOS architecture, которую можно усиливать данными и simulator budget без переписывания всей системы.

---

# 22. Дополнительные слайды для вопросов

### P1 — Demo recording

### P2 — Evolution of solution

- initial dictionary/heuristics? [не использовать, если не относится]
- direct OPM;
- surrogate;
- sparse search;
- MAS boundary;
- final constraints.

### P3 — MAS detailed sequence

Production → Injection → Coordinator → SearchPlanCompiler.

### P4 — WellST

Architecture + metrics + limitations.

### P5 — Reproducibility

Hashes, seed, container, OPM image.

### P6 — Classical diff

Помесячные charts и well-level events.

### P7 — Scalability

What is universal vs field-specific.

### P8 — Literature

Добавить после отдельного literature review.

### P9 — Technical

Commit, commands, hardware, runtime.

### P10 — Closed contour

Docker + local LLM + local surrogate + local CHDD.

---

# 23. Вопросы жюри и ответы

## «Зачем MAS, если optimizer всё считает?»

MAS решает planning problem: на каком участке control space искать, какие роли и action families приоритетны. Numerical optimizer решает numeric problem. Это separation of concerns и safety boundary.

## «Почему LLM нельзя дать rate напрямую?»

Потому что rate — physical control с hard constraints. Поэтому LLM output компилируется в typed SearchPlan, а rates создаёт deterministic optimizer.

## «Surrogate заменяет OPM?»

Нет. Он заменяет большую часть screening calls. Финальный evidence — отдельный simulator replay.

## «Почему ваш CHDD ниже classical?»

Потому что final AIOS policy была более bounded и safety-first. Classical использует более тонкое well-by-well continuous управление. Наш final search не успел выполнить достаточный continuous refinement и broad physical exploration.

## «Тогда в чём ценность AIOS?»

В автоматизации decision loop: ingest → planning → constrained search → fast surrogate → economic ranking → auditable schedule. Classical benchmark показывает economic target, AIOS показывает масштабируемую систему, способную переоптимизироваться при изменении условий.

## «Почему нельзя просто оптимизировать OPM напрямую?»

Можно, но стоимость растёт с размерностью control space. Track 2 требует surrogate именно для снижения simulator cost. Наша architecture позволяет тратить high-fidelity budget только на shortlist.

## «Как гарантируется корректность?»

Constraints, schema validation, parse-back, exact SHA binding и strict simulator gate.

## «Модель обучена хорошо?»

Она достаточно интегрирована для screening, но мы не делаем сильный generalization claim: artifact имеет `provisional_pretrain`, blind metrics отсутствуют.

## «Агенты реально работают?»

Да: есть Production Planner, Injection Planner, Coordinator, typed trace и live/offline modes. Но мы не утверждаем, что MAS ON уже доказал objective uplift над MAS OFF.

## «Почему classical распределяет воду лучше?»

По schedule snapshot видно, что classical использует более тонкие well-specific rates и почти полностью использует injection budget уже с января 2007. Наш SAFE использовал другой spatial allocation и более грубое action space. Причинный эффект каждой скважины требует ablation.

---

# 24. Что нельзя говорить на защите

Не говорить:

- «surrogate заменил OPM»;
- «MAS дал +X%», если это не matched A/B;
- «R1-W6-RATE195 — наш финальный результат»;
- «11919 млн ₽ — submission CHDD»;
- «surrogate имеет точность N%» без подтверждённого test split;
- «наше решение лучше classical», если речь про NPV;
- «well 6 объясняет весь gap»;
- «мы нашли global optimum».

---

# 25. Что можно говорить уверенно

- официальный validation result: 4666.4 / 4678.4;
- third place in published Track 2 table;
- 103-well / 224-month canonical runtime;
- bounded 3-role MAS implemented;
- numerical authority separated from LLM;
- WellST-v1 integrated;
- constraint engine implements final restrictions;
- Official CHDD is preserved authority;
- final schedule physically validated locally before submission;
- hashes/provenance/reproducibility implemented;
- Docker/UI/API available;
- classical NPV is higher;
- our cross-simulator spread in published values is smaller;
- final improvement path is continuous refinement + stronger surrogate + larger physical shortlist.

---

# 26. Что надо досчитать сегодня для действительно сильной защиты

Самый важный remaining task — quantitative **classical vs AIOS trajectory comparison**.

Нужно получить на одном simulator:

- monthly oil production;
- cumulative oil;
- monthly liquid production;
- cumulative liquid;
- monthly injection;
- cumulative injection;
- FPR;
- active producers/injectors;
- number of stop/start events;
- economic decomposition.

И построить:

1. oil rate AIOS vs classical;
2. cumulative oil;
3. water injection;
4. liquid production;
5. FPR;
6. cumulative discounted cash flow;
7. delta events by well.

Тогда обязательный organizer пункт:

> «где с точки зрения нефтяной специфики AIOS ведёт себя иначе, почему и какой эффект это даёт по ЧДД, добыче и закачке»

будет закрыт не словами, а графиками.

---

# 27. Гипотезы для проверки на этих графиках

Это **гипотезы**, пока не statements:

1. classical даёт больше ранней поддерживающей закачки;
2. classical лучше распределяет воду по injector efficiency;
3. classical использует selective shut-in менее эффективных producers;
4. AIOS быстрее упирается в producer setpoint cap, но physical liquid response остаётся ниже;
5. AIOS оставляет часть potential oil response из-за coarse action space;
6. различия по CHDD приходят в первую очередь из oil timing, а не из OPEX;
7. AIOS может иметь меньший simulator discrepancy из-за более conservative regime.

После расчёта оставить только подтверждённые hypotheses.

---

# 28. Самая перспективная improvement roadmap

Если жюри спросит «что вы бы сделали ещё за неделю»:

## 1. Continuous local refinement

После surrogate shortlist запускать DE/local optimizer на rates вокруг top candidate.

## 2. Physical active learning

Каждый strict OPM replay добавлять в acquisition dataset.

## 3. Better surrogate

- больше scenarios;
- explicit chronological split;
- blind test;
- pressure target;
- calibrated uncertainty.

## 4. Uncertainty-aware acquisition

Не выбирать максимальный predicted CHDD напрямую.

Использовать:

- predicted gain;
- ensemble disagreement;
- OOD;
- diversity;
- constraint margin.

## 5. Classical-seeded search

Использовать classical schedule не как answer, а как additional prior / starting point и проверять learned perturbations вокруг него.

## 6. Per-well explainability

Для каждого event хранить:

- source agent;
- optimizer event;
- local delta;
- field impact;
- constraint margins;
- predicted/physical economic delta.

---

# 29. Source map внутри репозитория

Начинать чтение:

- `README.md`;
- `docs/architecture.md`;
- `docs/aios_architecture.md`;
- `docs/mas-architecture.md`;
- `docs/optimizer_search.md`;
- `docs/constraints.md`;
- `docs/economics-and-chdd.md`;
- `docs/KT2_SURROGATE_STATUS.md`;
- `docs/evaluator-briefing.md`;
- `docs/demo-and-defense.md`;
- `docs/JUDGE_QA.md`;
- `docs/limitations.md`;
- `docs/requirements-compliance.md`.

Production source:

- `src/aios_track2/mas/`;
- `src/aios_track2/runtime/search_plan.py`;
- `src/aios_track2/optimization/`;
- `src/aios_track2/constraints/`;
- `src/aios_track2/surrogate/`;
- `src/aios_track2/economics/chdd.py`;
- `src/aios_track2/data/`;
- `src/aios_track2/api/`.

Surrogate artifact:

- `artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/`.

---

# 30. External/source files used for this dossier

Organizer materials provided in the project conversation:

- `AIOS_Финал_памятка.pdf`;
- `Техническое_задание_хакатона_«AIOS».docx`;
- `Кейс_для_участников_хакатона_трека№2.docx`;
- `Model_Z_Validation_max_sch.inc` — classical schedule;
- submitted `wells_schedule.inc` / `CANDIDATE_SAFE`;
- `submission_manifest.json`;
- `final_audit.txt`.

Published organizer values supplied by the team:

- team validation ranking;
- classical OPM/tNavigator CHDD.

---

# 31. Итоговый тезис защиты

Лучшее позиционирование проекта:

> Мы не строили LLM, которая сама управляет месторождением. Мы построили управляемую AIOS-платформу, в которой агенты формируют стратегию поиска, numerical optimizer формирует физические controls, surrogate ускоряет оценку, constraints гарантируют допустимость, а Official CHDD и high-fidelity simulator остаются независимыми authority. На validation case classical schedule оказался экономически сильнее примерно на 8.6–9%, и анализ schedule показывает, что главный резерв — более тонкая well-level continuous оптимизация и более сильный surrogate. При этом наша архитектура уже даёт воспроизводимый, трассируемый и масштабируемый путь от исходных данных до проверяемого wells_schedule.inc.

Это одновременно:

- признаёт реальный результат;
- не прячет недостатки;
- объясняет техническую ценность системы;
- показывает, что команда понимает, где именно находится следующий экономический uplift.

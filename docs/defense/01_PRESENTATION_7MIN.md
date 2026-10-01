# Финальная презентация: структура + речь на 7 минут

## Принцип

Не рассказывать историю «у нас есть агенты, ML и UI». Рассказать инженерную историю:

**задача → безопасная архитектура → быстрый surrogate search → проверяемый schedule → результат → честный разбор gap к classical.**

Памятка требует: официальный ЧДД, формальную постановку, путь к решению, архитектуру AIOS, surrogate, classical comparison, нефтяное объяснение, воспроизводимость, масштабируемость, closed contour и explainability по скважине.

---

## Слайд 1 — Результат и one-line solution — 35–40 сек

### На слайде
**AIOS Track 2 / Model Z**
- OPM Flow: **4666.4 млн ₽**
- tNavigator: **4678.4 млн ₽**
- **3 место Track 2**
- 103 скважины · 224 месяца

Схема одной строкой:

`MAS → SearchPlan → numerical optimizer → constraints → WellST → Official CHDD → physical validation → wells_schedule.inc`

### Что говорить
> Наша задача — автоматически сформировать управляющую последовательность для Model Z на 224 месяца и 103 скважины при жёстких технологических ограничениях. Мы получили подтверждённый организаторами ЧДД 4666.4 млн рублей в OPM Flow и 4678.4 млн в tNavigator. Архитектурно это гибридная AIOS: агенты управляют областью поиска, но не имеют права напрямую задавать финальные дебиты; численные controls формирует optimizer, trajectory быстро оценивает surrogate, а экономика и physical validation остаются независимыми.

---

## Слайд 2 — Формальная задача — 45 сек

### На слайде
**Объект:** Model Z, полный runtime inventory 103 wells, 01.01.2007–01.09.2025.

**Controls:**
- producer/injector rates;
- STOP/START;
- regional scaling;
- producer→injector conversion.

**Objective:** maximize Official CHDD / NPV.

**Constraints:**
- injection ≤ 600 m³/day;
- liquid ≤ 600 m³/day;
- pressure ≥ 108 atm;
- producer BHP ≥ 50;
- injector BHP ≤ 300;
- 16 mandatory repair windows;
- compensation 0.85–1.15 — preference/diagnostic.

### Что говорить
> Ключевая сложность — это не просто увеличить добычу. Вода для ППД ограничена 600 кубами в сутки, жидкость также ограничена 600, есть BHP, пластовое давление и обязательные ремонты. Поэтому задача — найти не максимальные rates, а пространственно и во времени выгодное распределение ограниченного ресурса управления.

---

## Слайд 3 — Архитектура AIOS и агенты — 60 сек

### На слайде
```
Scenario Analytics
      │
 ┌────┴───────────┐
 │                │
Production     Injection
Planner        Planner
 │                │
 └──────┬─────────┘
      Coordinator
           │
   CoordinatorDecision
           │
   SearchPlanCompiler
           │
       SearchPlan
           │
 Numerical Optimizer
           │
 ConstraintEngine
           │
       WellST
           │
   Official CHDD
           │
    Physical gate
```

Три красных запрета:
- LLM ≠ final rates
- LLM ≠ physics
- LLM ≠ CHDD

### Что говорить
> Агентная система состоит из трёх ролей. Production Planner анализирует добывающий фонд и предлагает bounded scope поиска. Injection Planner отдельно работает с нагнетательным фондом и распределением воды. Coordinator получает оба typed intent, фиксирует конфликт и формирует согласованное решение. После этого обязательный SearchPlanCompiler валидирует horizon, wells, roles и action families. Только numerical optimizer формирует конкретные rates. Поэтому LLM не является ни физическим, ни экономическим authority.

---

## Слайд 4 — Numerical core + surrogate — 60 сек

### На слайде
**Search**
- hierarchical sparse candidates;
- STOP / START / rate up/down;
- regional producer/injector scale;
- Beam Search;
- Differential Evolution utility;
- bounded budgets + deduplication.

**WellST-v1**
- 103 wells;
- embedding 24;
- static/initial/control encoders;
- GRU → set pooling/context → GRU;
- 8 targets.

Основные per-target MAE:
- WLPR 2.53
- WOMR 1.49
- WWIR 7.58
- BHP 30.85
- monthly oil 28.54

### Что говорить
> Высокоточная гидродинамика слишком дорогая для тысяч candidate evaluations, поэтому normal search использует surrogate. WellST кодирует статические, начальные и управляющие признаки каждой скважины, первый GRU моделирует временной отклик, set-pooling формирует field context, затем gated context возвращается в well-level representation и второй GRU выдаёт восемь физических targets. Важно: surrogate — screening model, не final truth. Мы не делаем claim о blind generalization: текущий artifact имеет provisional_pretrain.

---

## Слайд 5 — Trust / reproducibility — 50 сек

### На слайде
- ConstraintEngine до provider;
- TrajectoryValidator;
- trajectory constraints после provider;
- OfficialChddAdapter = один economic authority;
- schedule parse-back;
- SHA-256 binding;
- Docker;
- pinned OPM Flow 2026.04.

Final local candidate:
- `CANDIDATE_SAFE`
- schedule SHA: `7ec93189...`
- 16/16 repairs
- all final local gates pass.

### Что говорить
> Мы специально разделили predicted и physical evidence. Candidate сначала проверяется структурно и по ограничениям, затем одинаковым organizer CHDD calculator оценивается экономика. Финальный schedule был связан SHA-256 с replay evidence и отдельно проверен в OPM. Это позволяет воспроизводить не только число, но и точные bytes управляющей последовательности.

---

## Слайд 6 — AIOS vs Classical — 80–90 сек

### На слайде
| | AIOS | Classical |
|---|---:|---:|
| OPM Flow | **4666.4** | **5102.7** |
| tNavigator | **4678.4** | **5141.3** |
| OPM gap | | **−8.55% AIOS** |
| tNav gap | | **−9.00% AIOS** |
| OPM↔tNav spread | **12.0** | **38.6** |
| control style | bounded / hierarchical | fine-grained well-by-well |

Добавить 1 well example:
- injector 6, 01.2007:
  - Classical ~79.26 m³/day
  - AIOS 10 m³/day
- field injection 01.2007:
  - Classical ~595
  - AIOS ~550

### Что говорить
> Classical объективно сильнее по абсолютному ЧДД примерно на 9%, и мы это не скрываем. Schedule-level анализ показывает другое качество управления: classical использует гораздо более тонкие well-specific rates и другое пространственное распределение закачки. Например, уже в январе 2007 одна и та же ограниченная вода распределяется по injectors иначе. С нефтяной точки зрения это критично: ценность нагнетательной скважины определяется не объёмом закачки сам по себе, а полезным гидродинамическим откликом добывающего фонда. Наш final SAFE был более bounded и safety-first, а continuous well-level refinement и physical search budget были ограничены. Поэтому основной резерв — не «повысить field cap», а лучше распределять отбор и ППД между скважинами и во времени.

Обязательная оговорка:
> Мы не утверждаем, что well 6 причинно объясняет весь gap — для этого нужен matched ablation.

---

## Слайд 7 — Что даёт AIOS как система + roadmap — 55 сек

### На слайде
**Что уже есть**
- автоматическая перестройка при repair/cap changes;
- typed MAS;
- surrogate screening;
- auditable candidates;
- closed contour;
- Docker/UI/API;
- portable contracts.

**Следующая итерация**
1. more physical labels / active learning;
2. explicit train/dev/blind split;
3. uncertainty/OOD;
4. continuous local refinement top-K;
5. classical-seeded prior;
6. per-well causal replay.

### Финальная фраза
> На этом validation case classical schedule лучше по NPV. Но наша работа показывает production-like AIOS architecture: она отделяет reasoning от numerical authority, быстро исследует пространство вариантов, автоматически применяет ограничения и формирует воспроизводимый wells_schedule.inc. Следующий прирост экономики лежит в более сильном surrogate и continuous physical refinement, а не в переписывании всей системы.

---

# Что вынести в appendix

P1 — видео/live demo  
P2 — evolution of solution  
P3 — подробная MAS architecture  
P4 — WellST architecture + metrics  
P5 — reproducibility/hashes  
P6 — classical schedule diff  
P7 — scalability  
P8 — literature  
P9 — commands/hardware/runtime  
P10 — closed contour

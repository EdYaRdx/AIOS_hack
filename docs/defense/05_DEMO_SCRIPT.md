# Live demo — 2–3 минуты внутри защиты

## Цель demo

Не доказывать всю систему live. Показать:
1. система реально запускается;
2. architecture visible;
3. candidate trace объясним;
4. predicted и physical evidence разделены;
5. финальный artifact скачивается.

Памятка разрешает UI-доработки в ветке `ui`, но демонстрация должна опираться на frozen solution logic.

---

# Happy path

## 00:00–00:20 — Overview

Показать:
- Track 2 / Model Z;
- 103 wells / 224 months;
- official validation:
  - 4666.4 OPM
  - 4678.4 tNavigator
- organizer validated;
- AIOS vs Classical mini-comparison.

Фраза:
> На overview мы разделяем официальный validation result, текущие screening runs и historical research evidence.

---

## 00:20–00:45 — Decision pipeline

Показать схему:
MAS → SearchPlanCompiler → optimizer → constraints → surrogate → Official CHDD → physical validation.

Фраза:
> Ключевой safety boundary: агенты не пишут rates.

---

## 00:45–01:15 — MAS trace

Открыть один сохранённый run.

Показать:
- Production Planner intent;
- Injection Planner intent;
- Coordinator decision;
- compiled SearchPlan.

Выбрать один конкретный well/event.

Фраза:
> Здесь видно не chain-of-thought, а typed decision trace: почему скважина попала в search scope, какой action family разрешён и как Coordinator согласовал роли.

---

## 01:15–01:40 — Candidate explorer

Показать:
- baseline;
- candidate;
- changed wells;
- predicted CHDD label = screening;
- constraint status;
- provider/artifact identity.

Обязательно проговорить:
> predicted CHDD — не physical truth.

---

## 01:40–02:10 — Physical validation / trust center

Показать:
- final submitted candidate identity;
- schedule SHA;
- strict OPM evidence;
- constraints;
- organizer official result отдельным блоком.

Historical R1-W6-RATE195 должен быть в collapse/archive и не выглядеть как final submission.

---

## 02:10–02:30 — Classical comparison

Показать:
- 4666.4 vs 5102.7 OPM;
- 4678.4 vs 5141.3 tNav;
- one-well example;
- control style difference.

---

## 02:30–02:45 — Download

Нажать/показать download `wells_schedule.inc`.

Фраза:
> Output системы — не текстовый совет, а конкретный воспроизводимый schedule artifact.

---

# Что НЕ запускать live

- новый strict OPM replay — слишком долго;
- случайную wide optimization без подготовленного artifact;
- live Polza, если сеть нестабильна;
- anything that may display secrets;
- исторические evidence lanes как «current result».

---

# Fallback plan

Если Docker/UI падает:
1. открыть записанное видео;
2. показать stored screenshots;
3. открыть run report / MAS trace;
4. показать schedule hash и final audit;
5. показать official validation slide.

Формулировка:
> Live environment недоступен, поэтому показываем сохранённый воспроизводимый run с тем же frozen commit.

---

# Что приготовить заранее

- Docker image rebuilt;
- UI branch checkout;
- browser zoom 100%;
- one canonical run pinned in history;
- MAS trace pre-opened;
- final candidate pre-opened;
- classical comparison loaded;
- local backup video;
- no API keys on screen.

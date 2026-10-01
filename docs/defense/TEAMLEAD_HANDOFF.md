# AIOS Track 2 / Model Z — handoff для подготовки защиты

**Команда:** ROMASHKA_misis_guap_udgu_izhgtu

**Ветка документации:** defense-materials

**Freeze:** 68fff03c2184c83cee5b165884046e4fd67704dd
**Главный статус:** документ готов к сборке презентации, но два обязательных доказательства ещё требуют закрытия: organizer result receipt и unit-aware producer BHP revalidation.

## 1. Что мы сделали

Построили AIOS pipeline для поиска месячной последовательности управления Model Z. Архитектура отделяет агентное планирование, численный поиск, surrogate trajectory screening, ограничения, organizer CHDD и отдельную physical validation. LLM не назначает финальные дебиты и не считает CHDD.

## 2. Результаты

Значения, переданные команде как organizer validation:

| Система | OPM Flow | tNavigator |
|---|---:|---:|
| AIOS | 4666.4 млн руб. | 4678.4 млн руб. |
| Classical Model Z | 5102.7 млн руб. | 5141.3 млн руб. |

Заявленное место команды в Track 2 — 3. Classical выше по CHDD на этом case. До публикации приложите первичную organizer result table/receipt: точный источник не найден в проверенном комплекте.

Есть отдельный local final replay и отдельная physical evidence; они не являются organizer result. Не переносите их NPV в главный result slide. Local audit требует повторной проверки BHP: minimum 50 atm эквивалентен 50.6625 bara, тогда как в trajectory наблюдается 50.0 bara.

## 3. One-slide architecture

Scenario/evidence → Production Planner + Injection Planner → Coordinator / conflict evidence → SearchPlanCompiler → bounded numerical optimizer → WellST trajectory screening → ConstraintEngine / trajectory checks → Official CHDD ranking → отдельный Strict OPM physical validation.

Главная мысль: у каждого слоя собственная authority boundary; prediction не равно physical replay.

## 4. Agent architecture

- **Production Planner:** bounded producer scope и typed search intent.
- **Injection Planner:** bounded injector/region scope и typed intent.
- **Coordinator:** координация intents, scope/conflict evidence.
- **SearchPlanCompiler:** проверка limits и создание typed SearchPlan.
- **Numerical optimizer:** единственный слой, который формирует конкретные candidate controls.

OfflineTypedMasRunner работает без внешнего API. Live mode использует Polza при наличии ключа. Deterministic fallback на части live errors — отдельный путь, не OfflineTypedMasRunner. Не утверждать доказанный MAS uplift или безусловный Coordinator veto.

## 5. Surrogate

WellST-v1 — screening model на 103 скважины с 8 trajectory targets; per-well GRU, межскважинный pooling/context и gated mixing. Artifact статус: provisional_pretrain; blind metrics отсутствуют; split manifest рядом не найден. Поэтому показывайте модель как ускоритель candidate screening, не как высокоточный simulator substitute или blind-validated model.

## 6. Почему Classical выше

По сообщённым validation values Classical выше на 436.3 млн руб. OPM (8.55%) и 462.9 млн руб. tNavigator (9.00%). Расписания имеют разные well-level rate setpoints и injection allocation. Возможные факторы — allocation, timing, search coverage и surrogate error; причинное влияние ни одного из них не установлено без matching simulator trajectories/ablation.

## 7. Petroleum explanation

Injection volume сам по себе не определяет ценность скважины: важны injectivity, pressure support, displacement-front movement, producer response lag/amplitude, water breakthrough и drawdown. Используйте это как общий физический механизм. Не утверждайте, что именно well 6 вызвала измеренную часть CHDD gap или production loss.

## 8. Преимущества AIOS

Защищаемые преимущества — архитектурная управляемость, typed agent contracts, bounded search, разделение predicted и physical evidence, сохранённый organizer economics adapter, hashes/manifests и offline operation без внешнего LLM. Это свойства системы, не заявление о лучшем CHDD по сравнению с Classical.

## 9. Главные ограничения

- Primary organizer result receipt не приложен.
- Final local producer BHP audit смешал atm и bara; status — HOLD до корректной повторной проверки.
- Upload receipt final packet не найден.
- Candidate lineage не установлена доступными post-freeze search logs.
- Нет matching AIOS/Classical physical trajectories и реализованных production/injection deltas.
- WellST blind/test performance не подтверждён.
- Текущий remote UI не синхронизирован с local UI review fixes.

## 10. Слайды 1–7

1. Organizer validation result и архитектурный one-liner.
2. Формальная задача, horizon и hard constraints vs preference.
3. Архитектура и границы полномочий.
4. Три MAS роли, typed coordination, bounded optimizer.
5. WellST forward path и provisional caveat.
6. Classical выше по CHDD; schedule observations без causal claim.
7. Hashes/reproducibility и честный BHP HOLD с next steps.

Подробная речь и тайминг: [01_PRESENTATION_7MIN.md](01_PRESENTATION_7MIN.md).

## 11. What NOT to say

Не заявлять global optimum, MAS-caused uplift, blind accuracy, high-fidelity surrogate, AIOS beats Classical, universal simulator stability, causal well-level NPV, realized production deltas без trajectories, all physical gates passed или organizer receipt без подтверждения. Не смешивать organizer CHDD, local replay и иные research values.

## 12. Материалы

- [README — вход в defense pack](README.md)
- [Техническое досье](../DEFENSE_TECHNICAL_DOSSIER.md)
- [7-минутная речь](01_PRESENTATION_7MIN.md)
- [MAS по фактическому коду](02_MAS_ARCHITECTURE.md)
- [WellST и optimizer](03_SURROGATE_NUMERICAL_CORE.md)
- [Classical comparison](04_CLASSICAL_VS_AIOS.md)
- [Demo](05_DEMO_SCRIPT.md)
- [Jury Q&A](06_JURY_QA.md)
- [PDF draft](07_PDF_DESCRIPTION_DRAFT.md)
- [Evidence matrix](08_EVIDENCE_MATRIX.md)
- [Checklist](09_FINAL_CHECKLIST.md)
- [Полный documentation audit](10_DOCUMENTATION_FINAL_AUDIT.md)

# AIOS Track 2 / Model Z — комплект к защите

Рабочая ветка: `defense-materials`

Кодовый freeze: `68fff03c2184c83cee5b165884046e4fd67704dd`

Команда: ROMASHKA_misis_guap_udgu_izhgtu.

## IF YOU ONLY HAVE 20 MINUTES

1. [01_PRESENTATION_7MIN.md](01_PRESENTATION_7MIN.md)
2. [04_CLASSICAL_VS_AIOS.md](04_CLASSICAL_VS_AIOS.md)
3. [02_MAS_ARCHITECTURE.md](02_MAS_ARCHITECTURE.md)
4. [07_PDF_DESCRIPTION_DRAFT.md](07_PDF_DESCRIPTION_DRAFT.md)

Для передачи презентации сначала отправьте [TEAMLEAD_HANDOFF.md](TEAMLEAD_HANDOFF.md). Полная карта доказательств и блокирующих оговорок — [10_DOCUMENTATION_FINAL_AUDIT.md](10_DOCUMENTATION_FINAL_AUDIT.md); длинная техническая версия — [досье](../DEFENSE_TECHNICAL_DOSSIER.md).

## Три независимые поверхности результатов

| Evidence surface | Значение | Как интерпретировать |
|---|---:|---|
| Результат validation, предоставленный как официальный | OPM 4666.4; tNavigator 4678.4 млн руб.; место Track 2 — 3 | Основной результат команды по validation. Точная первичная таблица/receipt в доступных материалах не обнаружена; происхождение значения помечено как UNVERIFIED до приложения организаторского источника. |
| Локальный final pre-submission replay `CANDIDATE_SAFE` | 4544.521476075557 млн руб. | Локальный Strict OPM / Official CHDD результат, не organizer validation. Локальный audit имеет выявленное несоответствие единиц для producer BHP: нельзя повторять его вывод «все гейты PASS» до исправленной проверки. |
| Историческое исследование `R1-W6-RATE195` | 11919.928708790138 млн руб.; baseline 11773.948156824054; uplift ≈1.24% | Исторический pre-final campaign. Не submission NPV и не сопоставим напрямую с двумя строками выше. |

Не строить экономические uplift-сравнения между этими тремя средами.

## Defense pack

- [01 — речь и тайминг на 7 минут](01_PRESENTATION_7MIN.md)
- [02 — MAS по фактическому коду](02_MAS_ARCHITECTURE.md)
- [03 — WellST и numerical core](03_SURROGATE_NUMERICAL_CORE.md)
- [04 — AIOS и Classical](04_CLASSICAL_VS_AIOS.md)
- [05 — безопасный сценарий demo](05_DEMO_SCRIPT.md)
- [06 — вопросы жюри](06_JURY_QA.md)
- [07 — текстовое описание для PDF](07_PDF_DESCRIPTION_DRAFT.md)
- [08 — требования и доказательства](08_EVIDENCE_MATRIX.md)
- [09 — чек-лист перед защитой](09_FINAL_CHECKLIST.md)
- [10 — итоги независимой ревизии](10_DOCUMENTATION_FINAL_AUDIT.md)
- [handoff тимлиду](TEAMLEAD_HANDOFF.md)

## Критические статусы перед публичной защитой

- Локальная physical evidence связывает `CANDIDATE_SAFE` с SHA-256 `7ec93189cdb22c2d4b3731492a4af9c4da60e6a82295bec07a448fc1108a8b9e`; artifact находится в ignored `outputs/`, не в этом Git-коммите. Пакет говорит `ready_to_upload`, но receipt о передаче организаторам не найден.
- Порог producer BHP задан как 50 atm, тогда как OPM metric trajectory сообщает bara. Наблюдаемое 50.0 bara ниже 50 atm (=50.6625 bara). До пересчёта/повторной проверки итоговый constraint status — HOLD, не PASS.
- В проверяемой ветке UI есть маршруты «Обзор», «Оптимизация», «Запуски», «Физическая верификация», «Настройка», «Техническое». Исправления локального UI review не закоммичены в `origin/ui`; ветка UI не изменялась этим документационным заданием. Demo-скрипт не должен обещать отсутствующую кнопку/актуальный physical download.
- Конкретные официальные таблица validation, исходный receipt final packet, matching AIOS/Classical physical trajectories, split manifest и измерения hardware/runtime — приложить/досчитать, если они нужны для соответствующего claim.

## Терминология

Используйте: AIOS, MAS, Production Planner, Injection Planner, Coordinator, SearchPlanCompiler, numerical optimizer, WellST surrogate, ConstraintEngine, Official CHDD, physical validation, candidate, `wells_schedule.inc`.

`CANDIDATE_SAFE` — заявленная идентичность финального кандидата. `R1-W6-RATE195` и прежний baseline относятся к отдельному историческому research surface. Исторический uplift R1 — **1.2398606654427577% ≈ 1.24%**, не submission uplift.

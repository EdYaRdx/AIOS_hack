# AIOS Track 2 — defense pack

Ветка: `defense-materials`  
Freeze code: `68fff03c2184c83cee5b165884046e4fd67704dd`  
Команда: **ROMASHKA_misis_guap_udgu_izhgtu**  
Трек: **2 / Model Z**

Этот каталог — единая точка входа для подготовки финальной защиты. Материалы собраны по:
- памятке финалистов;
- техническому заданию AIOS;
- кейсу Track 2 / Model Z;
- нефтяной лекции организаторов;
- frozen-репозиторию;
- final submitted `CANDIDATE_SAFE`;
- classical `Model_Z_Validation_max_sch.inc`;
- опубликованным organizer validation results.

## Что читать

1. [MASTER DOSSIER](../DEFENSE_TECHNICAL_DOSSIER.md) — полное техническое досье.
2. [7-минутная презентация и речь](01_PRESENTATION_7MIN.md).
3. [Архитектура многоагентной системы](02_MAS_ARCHITECTURE.md).
4. [Surrogate + numerical core](03_SURROGATE_NUMERICAL_CORE.md).
5. [AIOS vs Classical: нефтяное сравнение](04_CLASSICAL_VS_AIOS.md).
6. [Сценарий live demo](05_DEMO_SCRIPT.md).
7. [Вопросы жюри и ответы](06_JURY_QA.md).
8. [Черновик PDF-описания](07_PDF_DESCRIPTION_DRAFT.md).
9. [Матрица claims/evidence](08_EVIDENCE_MATRIX.md).
10. [Финальный чек-лист](09_FINAL_CHECKLIST.md).

## Официальные числа, которые можно ставить на титул

**AIOS / ROMASHKA**
- OPM Flow: **4666.4 млн ₽**
- tNavigator: **4678.4 млн ₽**
- опубликованное место Track 2: **3**

**Classical Model Z**
- OPM Flow: **5102.7 млн ₽**
- tNavigator: **5141.3 млн ₽**

Разрыв:
- OPM: **−436.3 млн ₽ / −8.55%**
- tNavigator: **−462.9 млн ₽ / −9.00%**

Межсимуляторный разброс:
- AIOS: **12.0 млн ₽ (~0.257%)**
- Classical: **38.6 млн ₽ (~0.754%)**

Корректная формулировка: «на опубликованном validation case AIOS имеет меньшее расхождение ЧДД между OPM Flow и tNavigator». Не превращать это в универсальный claim точности/устойчивости.

## Главная история защиты

> Мы построили не LLM, которая напрямую управляет скважинами, а контролируемую AIOS-платформу. Production Planner и Injection Planner формируют bounded intent, Coordinator согласует их, SearchPlanCompiler превращает intent в безопасный план поиска, numerical optimizer задаёт конкретные controls, ConstraintEngine проверяет допустимость, WellST-v1 быстро прогнозирует trajectory, Official CHDD ранжирует candidates, а high-fidelity simulator остаётся независимым финальным gate.

На validation case classical schedule выше по абсолютному ЧДД примерно на 9%. Это надо показать честно. Главный наблюдаемый резерв AIOS — более точный surrogate и более тонкая well-level continuous оптимизация/пространственное распределение отбора и закачки.

# Classical vs AIOS — обязательный нефтяной блок защиты

## 1. Официальный количественный результат

| Simulator | AIOS | Classical | AIOS gap |
|---|---:|---:|---:|
| OPM Flow | **4666.4** | **5102.7** | **−436.3 млн ₽ / −8.55%** |
| tNavigator | **4678.4** | **5141.3** | **−462.9 млн ₽ / −9.00%** |

Межсимуляторный spread:
- AIOS: 12.0 млн ₽ (~0.257%)
- Classical: 38.6 млн ₽ (~0.754%)

Что можно сказать:
> Classical выше по абсолютному ЧДД. AIOS на данном опубликованном case имеет меньшее расхождение между двумя simulator implementations.

Что нельзя:
> «AIOS точнее/устойчивее вообще».

---

# 2. Что требует организатор

Не просто показать таблицу NPV. Нужно объяснить:
1. где AIOS управляет иначе;
2. почему это имеет нефтяной смысл;
3. какой эффект по добыче;
4. какой эффект по закачке;
5. как это связано с ЧДД.

---

# 3. Что видно непосредственно из schedule-level анализа

## 3.1. Classical — fine-grained well-by-well control

В classical schedule много индивидуальных continuous rates:
- 79.256559
- 40.778055
- 106.001051
- 12.571445
- и т.п.

AIOS final SAFE заметно чаще использует масштабированные/квантизованные уровни:
- 2.6667
- 8
- 10.6667
- 13.3333
- 18.6667
- и т.п.

**Наблюдаемый вывод:** classical тоньше использует continuous control space.

---

## 3.2. Срез 01.01.2007

Из проведённого schedule audit:

Classical:
- 73 producer commands;
- 59 OPEN / 14 SHUT;
- producer LRAT setpoints суммарно ~406.84 m³/day;
- 13 injectors;
- injection setpoint ~595 m³/day.

AIOS SAFE:
- другое распределение active fund и rates;
- total injection setpoint ~550 m³/day в стартовом месяце.

Это не значит «595 всегда лучше 550». Это показывает более агрессивную раннюю pressure-support strategy у classical.

---

## 3.3. Конкретный пример: injector 6

01.01.2007:
- Classical: ~79.26 m³/day
- AIOS: 10 m³/day

Field injection:
- Classical ~595
- AIOS ~550

**Нефтяной смысл:** при ограниченном общем water budget важно не только количество воды, а её spatial placement.

Нефтяная лекция организаторов прямо подчёркивает:
- ценность injector определяется полезным гидродинамическим откликом, а не Qinj сам по себе;
- одинаковая компенсация может соответствовать как эффективному вытеснению, так и неэффективной циркуляции;
- перераспределение отбора и закачки меняет поле давлений и вовлечение зон.

Поэтому корректная формулировка:
> Classical и AIOS распределили ограниченный water budget между injectors по-разному. Это могло привести к различной pressure support, фронту вытеснения и oil response.

Некорректно:
> «well 6 дал нам −436 млн ₽».

Для причинности нужен matched simulator ablation.

---

# 4. Почему один field cap ничего не гарантирует

Условия:
- Qinj field ≤ 600;
- Qliq field ≤ 600.

Но:
`600 m³/day` через эффективные injectors ≠ `600 m³/day` через неэффективные injectors.

И:
высокий producer target ≠ фактически достижимый liquid/oil response.

На нашем local strict replay для final candidate:
- schedule production setpoint max = 600;
- physical total liquid max = ~447.38;
- physical injection max = ~598.54.

Это наглядно показывает:
> control setpoint и фактический reservoir response — разные величины.

---

# 5. Почему classical получил выше ЧДД: наиболее защищаемые причины

## A. Более тонкий continuous well-level control
Подтверждено schedule structure.

## B. Иное spatial allocation injection
Подтверждено well-level rates, но causal economic contribution каждой well не доказан.

## C. Более агрессивное использование раннего injection budget
В январе 2007 classical ближе к cap. Из-за WACC 10% ранний oil response экономически весит больше позднего. Это **гипотеза causal mechanism**, а не доказанный ablation.

## D. AIOS final candidate был safety-first
Подтверждено final audit:
- 16 repairs;
- period-only;
- field caps;
- BHP;
- FPR;
- strict replay.

## E. Ограниченная fidelity surrogate
Подтверждено artifact status и campaign disagreement. Это объясняет, почему optimizer не мог идеально ранжировать весь physical space.

## F. Недостаточный continuous physical refinement
Архитектура позволяла bounded/sparse search, но финальная campaign не исчерпала continuous rate space. Classical benchmark показывает оставшийся economic headroom.

---

# 6. Что говорить про добычу и закачку

Пока без organizer trajectory files нельзя честно приписать весь −9% конкретному cumulative oil/injection delta.

Поэтому в основной презентации:
- показываем official CHDD;
- показываем schedule/control differences;
- объясняем petroleum mechanism;
- явно отмечаем, что causal attribution требует matched replay.

Если удастся получить/выгрузить одинаковые simulator trajectories для обоих schedules, обязательные графики:
1. oil rate vs time;
2. cumulative oil;
3. liquid rate;
4. injection rate;
5. FPR;
6. active well count;
7. discounted cash flow.

---

# 7. Сильный тезис без overclaim

> Наш AIOS не проиграл потому, что «агенты плохо рассуждают». Финальный gap сформировался на уровне качества numerical/physical search: bounded action space, provisional surrogate и ограниченный budget физического refinement. Classical использует более fine-grained well-level control. Наша архитектура специально разделяет эти уровни, поэтому следующий шаг — улучшить surrogate и continuous refinement, не меняя safety boundaries MAS/constraints/economics.

---

# 8. В чём AIOS имеет системное преимущество при меньшем NPV

Не говорить «лучше classical по экономике».

Говорить про system capability:
- автоматически перестраивает search при новом repair/cap;
- может быстро screen many candidates surrogate-моделью;
- хранит provenance каждого решения;
- отделяет agent reasoning от numeric truth;
- fail-closed constraints;
- reproduce-by-hash;
- может работать без внешнего LLM;
- переносится на другое field через новый inventory/features/surrogate/constraint profile.

---

# 9. Что добавить на comparative slide

Минимальный блок:

```
AIOS          4666.4 OPM / 4678.4 tNav
Classical     5102.7 OPM / 5141.3 tNav

Why gap?
1) fine-grained continuous controls
2) different spatial water allocation
3) stronger case-specific tuning
4) provisional surrogate / limited physical refinement

What AIOS adds?
automatic constrained re-optimization + auditability + scalable screening
```

# Judge Q&A

> **Superseded for the final defense pass.** Use [docs/defense/06_JURY_QA.md](defense/06_JURY_QA.md) for current candidate identity, results and limitations. This earlier Q&A predates the CANDIDATE_SAFE evidence review.

Короткие ответы для защиты. Расширенная версия сохранена в
[judge-qa.md](judge-qa.md).

## 1. Что делает система?

Ищет bounded управляющие воздействия на скважины, проверяет ограничения,
прогнозирует trajectory через provider и ранжирует baseline/candidates одним
экономическим authority — `OfficialChddAdapter`.

## 2. Где здесь MAS?

MAS формирует typed search intent: области, приоритеты, роли и action families.
Он не пишет final rates, не создаёт trajectory и не считает CHDD.

## 3. Кто принимает численное решение?

`SearchPlanCompiler` валидирует intent, numerical optimizer создаёт конкретные
controls, `ConstraintEngine` решает admissibility, а `OfficialChddAdapter`
считает экономику. MAS не является numerical authority.

## 4. MAS даёт лучший результат?

Функциональность и trace подтверждены. Объективное преимущество MAS над MAS OFF
в matched A/B не подтверждено, поэтому такого claim нет.

## 5. Что означает predicted CHDD?

Это Official CHDD, применённый к trajectory от surrogate. Это screening evidence,
а не strict OPM truth и не submission NPV.

## 6. Что означает текущий физический результат?

`R1-W6-RATE195`: well 6 injector `RATE 195`,
`11919.928708790138 M RUB`, `+145.98055196608402 M RUB`, `+1.2398606654427577%`,
2/2 reproductions, absolute diff `0.0`, fidelity `PROVISIONAL_STRICT_OPM`.

## 7. Почему в документации есть H14-001?

H14-001 — исторический локальный reference (well 6, RATE 200). Он сохранён для
provenance и не является текущим physical incumbent.

## 8. Почему predicted и physical числа разные?

Они используют разные trajectory surfaces и evidence lanes. Одинаковый Official
CHDD не превращает их в одну сопоставимую физическую шкалу.

## 9. Что происходит без artifact или Strict OPM?

`team_surrogate` блокируется fail-closed при отсутствии artifact. При недоступном
Strict OPM UI сообщает о недоступности окружения; сохранённое evidence не
переписывается и не считается failed.

## 10. Готов ли проект для submission?

Инженерный predicted workflow и UI готовы для documented provisional path.
Organizer-native parity, protected labels и submission NPV остаются внешними
гейтами.

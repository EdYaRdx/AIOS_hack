# ADR 0001: Использовать official CHDD

## Статус

Accepted

## Контекст

Организаторы предоставили methodology CHDD и официальный Python implementation
для economic evaluation. Методика задаёт deterministic discounted cash flow и
total CHDD для well-management scenario; Track 2 требует NPV/CHDD и сохраняет
финальную проверку по organizer rules.

В репозитории нет эксперимента, сравнивающего official CHDD с learned
economic evaluator. Поэтому расчёт через surrogate не является альтернативой
официальной формуле.

Предполагается, что physical/operational trajectory можно детерминированно
адаптировать к входу evaluator, а constraints нужно проверять до economic
scoring. Полный canonical trajectory-to-CHDD contract и часть organizer
validation behavior остаются предметом проверки.

## Решение

Organizer-provided CHDD methodology и Python implementation остаются
authoritative economic evaluator.

```text
surrogate trajectory
    -> deterministic constraint evaluation
    -> official CHDD implementation
    -> NPV
```

Surrogate не заменяет official CHDD. Project code может только оборачивать или
адаптировать immutable organizer implementation.

## Обоснование

CHDD задан организаторами. Learned approximation добавила бы экономическую
ошибку и отдельную поверхность валидации, не меняя official scoring definition.

## Последствия

Плюсы: экономический score соответствует methodology, surrogate error отделён
от economic error, результат deterministic и audit-friendly.

Минусы: нужен строгий trajectory adapter, расчёт зависит от скорости official
package, а изменения organizer package потребуют поддерживать adapter.

## Рассмотренные альтернативы

- Neural NPV как primary scorer — отклонено: это приближение доступного
  deterministic authority.
- Повторная реализация CHDD в проекте — отклонено: формулы могут разойтись.

## Evidence

- organizer methodology и technical assignment в `docs/organizer/`;
- `external/organizer/chdd/original/extracted/CHDD_PYTHON/chdd_model.py`;
- `external/organizer/chdd/original/extracted/CHDD_PYTHON/README.md`.

## Условия пересмотра

Решение пересматривается только при появлении superseding authoritative
evaluator, изменении methodology или verified требования использовать другой
расчёт.

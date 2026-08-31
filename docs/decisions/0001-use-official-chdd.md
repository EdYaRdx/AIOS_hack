# ADR 0001: Использовать официальный CHDD

## Статус

Accepted.

## Контекст

Организаторы предоставили методику CHDD и официальный Python implementation
для economic evaluation. Методика задаёт deterministic discounted cash flow и
total CHDD для well-management scenario. Track 2 требует NPV/CHDD и сохраняет
финальную проверку по organizer rules.

Learned economic evaluator не доказан и не может заменить официальный расчёт.
Physical/operational trajectory сначала проходит constraints, затем
детерминированно адаптируется к входу evaluator.

## Решение

Organizer-provided CHDD methodology и Python implementation остаются
authoritative economic evaluator:

```text
surrogate trajectory
    -> deterministic constraint evaluation
    -> official CHDD implementation
    -> NPV
```

Surrogate не заменяет CHDD. Project code может только оборачивать или
адаптировать immutable organizer implementation.

## Последствия

Экономический score соответствует methodology, surrogate error отделён от
economic error, а результат audit-friendly. Цена — строгий trajectory adapter
и зависимость от organizer package.

## Отклонённые альтернативы

- Neural NPV как primary scorer — approximation не заменяет authority.
- Повторная реализация формул CHDD — создаёт риск расхождения.

## Evidence и пересмотр

Evidence: organizer methodology и
`external/organizer/chdd/original/extracted/CHDD_PYTHON/chdd_model.py`.
Решение пересматривается только при superseding authoritative evaluator,
изменении methodology или verified требовании другого расчёта.

# ADR 0005: OPM Flow пока не authoritative truth engine

## Статус

Accepted; high-fidelity execution dependency сейчас blocked/unverified.

## Контекст

Организаторы предоставили Model Z reservoir simulation deck и include files.
Original deck содержит keyword `PINCHREG` и должен оставаться неизменным.

В репозитории нет успешного unchanged-Model-Z OPM Flow run, simulator parity
или воспроизводимого compatibility experiment. Поэтому OPM Flow не доказан как
authoritative high-fidelity executor. Текущий blocker связан с совместимостью
или execution вокруг `PINCHREG`, но точная compatible версия, configuration,
лицензия и runtime path неизвестны.

## Решение

Не считать OPM Flow authoritative high-fidelity engine для unchanged Model Z,
пока совместимость не продемонстрирована.

Нельзя молча менять deck semantics или physics ради запуска в другом simulator.
Modified-deck experiment должен быть явно non-authoritative и находиться вне
immutable organizer original. High-fidelity active learning зависит от
verified Model Z simulator path.

## Обоснование и последствия

Непроверенный или семантически изменённый simulator не может быть ground truth
для labels, optimizer validation или финальных claims. Поэтому сохраняются
provenance originals и разделение compatibility experiments. Цена — labels и
end-to-end verification остаются blocked.

## Рассмотренные альтернативы

- Считать любой modified-deck run truth — отклонено.
- Редактировать `PINCHREG` в organizer original — запрещено.
- Навсегда считать OPM Flow несовместимым — отклонено: отсутствие проверки не
  доказывает постоянную несовместимость.

## Evidence

- `external/organizer/model_z/original/extracted/Model_Z/Model_Z_grid.inc`
  содержит `PINCHREG`;
- `external/organizer/model_z/README.md` фиксирует immutability и warning.

## Условия пересмотра

Нужен воспроизводимый unchanged-Model-Z run с simulator version,
configuration, проверенными outputs и acceptance/parity criteria. Новый ADR
должен явно supersede ADR 0005.

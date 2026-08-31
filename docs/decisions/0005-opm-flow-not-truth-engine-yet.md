# ADR 0005: OPM Flow пока не authoritative truth engine

## Статус

Accepted; high-fidelity execution dependency сейчас blocked/unverified.

## Контекст

Организаторы предоставили Model Z reservoir simulation deck и include files.
Original deck содержит `PINCHREG` и должен оставаться неизменным.
Успешный unchanged-Model-Z OPM Flow run, simulator parity и воспроизводимый
compatibility experiment отсутствуют.

## Решение

Не считать OPM Flow authoritative high-fidelity engine для unchanged Model Z,
пока совместимость не продемонстрирована. Нельзя молча менять deck semantics
или physics ради запуска в другом simulator. Modified-deck experiment должен
быть явно non-authoritative и находиться вне immutable organizer original.

## Последствия и альтернативы

Непроверенный или семантически изменённый simulator не может быть ground truth
для labels, optimizer validation или final claims. Считать любой modified-deck
run truth и редактировать `PINCHREG` в organizer original запрещено.

## Evidence и пересмотр

Evidence: `Model_Z_grid.inc` содержит `PINCHREG`, а
`external/organizer/model_z/README.md` фиксирует immutability.
Нужен воспроизводимый unchanged run с simulator version, config, outputs и
acceptance/parity criteria. Новый ADR должен явно supersede ADR 0005.

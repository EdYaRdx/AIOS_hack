# Эксперименты и evidence

В журнал попадают только воспроизводимые запуски. Synthetic/mock и predicted
trajectories не доказывают Model Z physics и не являются organizer-verified NPV.

| ID | Статус | Данные | Вопрос | Результат |
|---|---|---|---|---|
| EXP-001 | COMPLETED | SYNTHETIC/MOCK | Работают ли compact/graph ridge interfaces и candidate pipeline? | Интерфейсы работают; graph улучшил искусственные targets |
| EXP-002 | BLOCKED | VERIFIED MODEL Z | Улучшает ли graph conditioning Model Z forecast? | Нет verified labels |
| EXP-003 | BLOCKED | VERIFIED MODEL Z | Запускается ли unchanged Model Z в authoritative simulator? | Заблокировано `BLK-001` |
| CHDD-REG-001 | COMPLETED WITH LIMITATIONS | organizer package | Проходит ли CHDD core? | 9 passed, 2 cross-language tests skipped |
| EXP-004 | COMPLETED / PROVISIONAL | WellST artifact | Проходит ли surrogate product contour? | Direct inference, validation, CHDD, schedule и parse-back проходят |

## EXP-001

Seed `20260823`; 240 synthetic rows; chronological split 168/36/36. Compact
test RMSE: WLPR 3.2939, WOMR 0.9407. Graph test RMSE: WLPR 0.3343, WOMR
0.2881. Улучшение ожидаемо для synthetic neighbor signal и не переносится
автоматически на Model Z.

## EXP-004

Artifact `wellst-v1-48c39a794613`, seed `42`, 103 wells, 4 monthly steps.
MAS-OFF run: baseline `26.27111324503103`, optimized
`26.793632537225776`, delta `+0.5225192921947439`. Это provisional signal;
economic authority — только official CHDD, high-fidelity claim отсутствует.

## Правила следующих экспериментов

Сначала фиксируются artifact, scenario, horizon, CHDD config, seed и budget.
Затем сравниваются MAS OFF/ON и профили `conservative`/`normal`/`wide`.
Сохраняются candidate counts, rejects, repairs, validation, provenance и
runtime. Большой tuning начинается только после verified Model Z labels.

# Эксперименты

В журнал попадают только воспроизводимые запуски. Synthetic/mock данные не
доказывают физику Model Z и не являются подтверждённым Model Z NPV.

| ID | Статус | Данные | Вопрос | Результат | Артефакт |
|---|---|---|---|---|---|
| EXP-001 | COMPLETED | SYNTHETIC/MOCK | Работают ли compact/graph ridge interfaces и candidate pipeline? | Интерфейсы работают; graph улучшил искусственные targets, но это не Model Z evidence. | `experiments/configs/exp_001.json`, `experiments/results/EXP-001/result.json` |
| EXP-002 | BLOCKED | VERIFIED MODEL Z | Улучшает ли graph conditioning leakage-safe Model Z forecast? | Нет verified labels. | Нет |
| EXP-003 | BLOCKED | VERIFIED MODEL Z | Запускается ли unchanged Model Z в authoritative simulator? | Заблокировано `BLK-001`. | Нет |
| CHDD-REG-001 | COMPLETED WITH LIMITATIONS | organizer package | Проходят ли тесты поставленного CHDD core? | 9 passed, 2 cross-language tests skipped; input-selection ограничен filename mismatch. | История в `docs/progress.md` |

## EXP-001

- Seed: `20260823`; 240 synthetic rows; chronological split 168/36/36.
- Compact test RMSE: WLPR 3.2939, WOMR 0.9407.
- Graph test RMSE: WLPR 0.3343, WOMR 0.2881.
- Улучшение ожидаемо, потому что synthetic target был построен с neighbor
  signal; перенос на Model Z не доказан.
- OOD на тестовых сегментах показывает distribution shift, а не quality claim.
- Experiment script оценил 41 candidate и получил synthetic/mock CHDD value.

Все результаты выше являются evidence интерфейсов и воспроизводимости, а не
подтверждением reservoir physics, Model Z или submission NPV.

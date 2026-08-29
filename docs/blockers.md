# Блокеры

| ID | Приоритет | Тип | Статус | Описание | Влияние |
|---|---|---|---|---|---|
| BLK-001 | P0 | external | OPEN | Нет проверенного authoritative simulator path для unchanged Model Z; совместимость OPM Flow с `PINCHREG` не подтверждена. | Нет high-fidelity labels, simulator-confirmed schedule и подтверждённого Model Z NPV. |
| BLK-002 | P1 | external | OPEN | Полный набор organizer validation limits не представлен как machine-readable contract. | Часть проверок остаётся `unknown/unconfigured`; пределы нельзя выдумывать. |
| BLK-003 | P2 | organizer material | CONTAINED | `docs/internal/prompts/prompt_0.md`–`prompt_9.md` пусты. | Файлы сохранены для provenance; runtime не зависит от них. |
| BLK-004 | P2 | organizer package | CONTAINED | В extracted CHDD CLI есть filename encoding mismatch с тестом input selection. | Adapter импортирует `chdd_model.py` напрямую; originals не переименовываются. |
| BLK-005 | P0 | external data | OPEN | Нет verified Model Z trajectory label dataset. | Настоящий surrogate и Model Z quality metrics создать нельзя. |
| BLK-006 | P2 | local environment | OPEN | Docker CLI есть, но Docker Desktop Linux daemon не запущен. | Docker build/runtime на этой машине не подтверждены. |

Блокер ограничивает только зависящие от него заявления. Он не отменяет
проверенную synthetic/mock интеграцию, тесты или официальный CHDD adapter.

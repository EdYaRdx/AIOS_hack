# Блокеры и ограничения

| ID | Приоритет | Тип | Статус | Описание | Влияние |
|---|---|---|---|---|---|
| BLK-001 | P0 | external | OPEN | Нет проверенного authoritative simulator path для unchanged Model Z; OPM Flow/PINCHREG compatibility не подтверждена. | Нет high-fidelity labels, simulator-confirmed schedule и Model Z NPV |
| BLK-002 | P1 | organizer material | OPEN | Полный organizer validation profile не представлен как machine-readable contract. | Часть limits остаётся `unknown/unconfigured` |
| BLK-003 | P0 | external data | OPEN | Нет verified Model Z trajectory label dataset и labelled development package. | Нельзя заявить final surrogate quality или HF replay |
| BLK-004 | P1 | local environment | OPEN | Docker CLI есть, но Docker Desktop Linux daemon не запущен. | Docker build/runtime не подтверждены на текущей машине |
| BLK-005 | P1 | local/external network | OPEN | Phase 5 live retest получил `FileNotFoundError` при HTTPS connection к Polza. | MAS ON acceptance и current `llm-smoke` требуют повторной проверки после восстановления transport |
| BLK-006 | P2 | organizer package | CONTAINED | В extracted CHDD CLI есть filename encoding mismatch с input-selection test. | Adapter импортирует `chdd_model.py` напрямую; originals не переименовываются |

Блокеры ограничивают только зависящие от них claims. Они не отменяют
offline tests, provisional surrogate integration или official CHDD adapter.

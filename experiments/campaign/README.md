# Campaign storage

Это durable storage для будущей автономной NPV-кампании. В Phase 8 здесь
сохранены валидированный initial-state snapshot, sanitized provenance,
resource tiers и imported strict-OPM evidence. Длинный поиск не запускался.

Главные файлы:

- `initial_state/` — 103-well real/provisional initial state;
- `configs/baseline_real_initial_state_v1.json` — канонический MAS OFF baseline;
- `configs/resource_tiers.json` — reproducible smoke/exploration/confirmation/large-final tiers;
- `state.json` — текущее resumable состояние;
- `ledger.jsonl` — append-only experiment ledger;
- `incumbents.json` — раздельные surrogate и strict-OPM incumbents;
- `promotions/` — Top-K передача surrogate-кандидатов на replay;
- `replays/` — machine-readable replay records;
- `evidence/` — imported evidence и split policy.

Запуск, resume, запись результата и проверки описаны в
[`docs/autonomous_npv_campaign.md`](../../docs/autonomous_npv_campaign.md).
Raw model/OPM arrays не копируются в этот каталог; большие/generated файлы
остаются под `artifacts/` и `outputs/`, которые уже игнорируются Git.

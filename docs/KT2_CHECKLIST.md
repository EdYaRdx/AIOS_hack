# Чек-лист KT2

## Готово

- [x] Текущий product и organizer originals сохранены.
- [x] Upstream WellST audit выполнен, commit зафиксирован.
- [x] Artifact schema, hashes, dimensions, inventory и targets проверены.
- [x] Добавлены typed fail-closed errors для missing/incompatible artifact и runtime.
- [x] Добавлены provider conformance и direct inference tests.
- [x] Проверены CandidateEvaluator, официальный CHDD, schedule writer и parse-back.
- [x] Provenance artifact сохраняется в trajectory, report и API/UI metadata.
- [x] Новый artifact `wellst-v1-ec95df7f7c95` прошёл direct/full-horizon, MAS OFF/ON,
  experiment runner и Docker read-only mount acceptance.
- [x] `.env`, artifact weights и generated outputs игнорируются Git.
- [x] Русский README и текущий KT2 documentation package подготовлены.

## Частично / заблокировано

- [x] MAS ON surrogate E2E: bounded live smoke прошёл; одна transient schema failure
  зафиксирована, numerical core не менялся.
- [x] Docker build/runtime: image и container с read-only artifact mount проверены.
- [ ] Train/development metrics: artifact metrics не имеют однозначной split label.
- [ ] Unchanged high-fidelity Model Z execution: OPM Flow/PINCHREG compatibility не доказана.
- [ ] Final surrogate и submission evidence: не готовы.

## Правила claims

- `known_stub` и `synthetic_mock` — development evidence.
- `team_surrogate` — predicted/provisional evidence.
- `verified_high_fidelity` — отдельный organizer-authoritative статус.
- CHDD считается только `OfficialChddAdapter`.
- Historical priors не становятся новыми hard constraints.

# Прогресс проекта

Дата обновления: 2026-09-01.

## Phase 5 — KT2 integration

- Проверены текущий product и Accepted ADR boundaries.
- Проверен upstream WellST source на commit
  `9ce494522ea4c1b325d4f5ff0f5abdb40f9d905b`.
- Проверен локальный artifact `wellst-v1-48c39a794613`.
- Зарегистрирован `TeamSurrogateTrajectoryProvider` с typed fail-closed
  missing/incompatible artifact errors.
- Добавлены provider conformance tests, direct inference tests и API/UI
  metadata для artifact.
- Добавлен canonical `configs/kt2_surrogate_demo.json`.
- Проверен путь provider -> validator -> CandidateEvaluator -> official CHDD ->
  schedule -> parser parse-back.
- Подготовлена русская KT2 documentation surface.
- `100 passed`, compileall и pip check проходят.
- MAS-OFF provisional E2E проходит.
- MAS-ON повтор заблокирован локальным Polza HTTPS `FileNotFoundError`.
- Docker заблокирован отсутствующим Docker Desktop Linux engine.

## Текущая матрица

```text
CORE / OPTIMIZER / OFFICIAL CHDD = READY
AIOS / API / UI = READY FOR OFFLINE USE
TEAM SURROGATE CODE / INFERENCE = READY
PROVISIONAL SURROGATE E2E = READY FOR MAS-OFF
LIVE MAS = PRIOR EVIDENCE READY; CURRENT RETEST BLOCKED
DOCKER = BLOCKED BY LOCAL DAEMON
HIGH-FIDELITY MODEL Z = BLOCKED
SUBMISSION = NOT READY
```

## Исторические фазы

Phase 1 закрыла core integration hardening, Phase 3A — runtime wiring и stable
RunResult, Phase 4A — numerical hardening, Phase 4B — live MAS/Polza/UI,
Phase 4C — LLM reliability, Phase 4D — SearchPlan executability и historical
priors. Старые evidence сохраняются в `docs/internal/**` и не являются
источником текущих flags.

## Следующий шаг

После восстановления Polza transport повторить live smoke и MAS ON surrogate
E2E. После получения verified Model Z labels выполнить фиксированную matrix
MAS OFF/ON и profiles. Большой tuning, MARL, новый optimizer и новую physics
до этих evidence не начинать.

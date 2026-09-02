# Прогресс проекта

Дата обновления: 2026-09-02.

## Phase 6 - Final Platform Hardening

- Добавлена явная модель knowledge state для ограничений: `known`, `unknown`,
  `not_applicable`.
- Добавлен post-trajectory gate; известные violations отклоняются до CHDD.
- Удалены фиктивные limit values; отсутствующие organizer limits остаются
  explicit unknown.
- Зафиксирован START contract для well с предыдущим active control.
- Readiness собран в один evidence-aware `ReadinessSnapshot`.
- Добавлены performance timings и acceptance runner для 103 wells × 224 months.
- Добавлены deterministic allowlist package, secret scan, manifest и checksums.
- Добавлены `DecisionExplanation`, candidate changes и Scenario Inspector API/UI.
- Добавлен bounded MAS review/replan с максимумом двух итераций.
- Добавлен generic experiment record и JSON/CSV export.
- Описан initial-state contract; demo values не выдаются за dynamic Model Z state.
- Корневой README обновлён как landing page проекта на русском языке.

## Фактическая проверка

```text
pytest: 108 passed in 11.28s
compileall: passed
pip check: No broken requirements found
git diff --check: passed
```

Full-horizon product acceptance прошёл на `synthetic_mock` и локальном
`team_surrogate`: по 103 wells, 224 monthly steps и 23 072 expected trajectory
points. В обоих прогонах trajectory validated, CHDD выполнен, schedule записан и
supported-subset parse-back совпал.

## Текущая матрица

```text
PRODUCT CORE / OPTIMIZER / OFFICIAL CHDD = FROZEN
CONSTRAINT KNOWLEDGE / POST GATE / START = READY
FULL-HORIZON PRODUCT RUNTIME = READY
PACKAGING / SECRET SCAN / EXPERIMENT RECORD = READY
SCENARIO INSPECTOR / EXPLANATION / BOUNDED MAS REVIEW = READY
INITIAL STATE CONTRACT = READY; REAL DYNAMIC STATE = BLOCKED
TEAM SURROGATE = PROVISIONAL; FINAL SURROGATE = BLOCKED
HIGH-FIDELITY MODEL Z / ORGANIZER PARITY = BLOCKED
DOCKER BUILD/RUNTIME = NOT VERIFIED; local daemon unavailable
SUBMISSION = NOT READY
```

## Следующий фактический шаг

Получить verified artifact/initial-state evidence и повторить описанный workflow.
После этого можно запускать controlled MAS OFF/ON comparison и tuning. До этих
данных не добавляются guessed limits, MARL, новая physics или новый optimizer.

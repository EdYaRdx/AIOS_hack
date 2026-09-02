# Прогресс проекта

Дата обновления: 2026-09-02.

## Phase 7 - New surrogate artifact integration - complete

- Новый `WellST-v1` artifact `wellst-v1-ec95df7f7c95` принят через существующий
  `TeamSurrogateTrajectoryProvider`.
- Добавлена adapter-only совместимость с `prediction_mode=absolute` и default
  `baseline_*` checkpoint metadata; product core, optimizer, MAS, constraints и
  Official CHDD не менялись.
- Static feature schema расширен artifact-side с 2 до 17 признаков; runtime
  context содержит 103 wells, 8 initial, 7 control и 8 target features.
- Manifest/config/context/checkpoint hashes проверены; старый
  `wellst-v1-48c39a794613` сохранён для rollback.
- Direct inference, MAS OFF/ON, 224-month full horizon (`23,072/23,072`),
  API/UI, experiment runner и Docker read-only mount прошли.
- Новый artifact промотирован только в `current provisional`; real initial
  state, organizer parity и high-fidelity Model Z остаются неподтверждёнными.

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
pytest: `111 passed in 12.37s`
compileall: passed
pip check: No broken requirements found
git diff --check: passed
```

Full-horizon product acceptance прошёл на `synthetic_mock` и локальном
`team_surrogate`: по 103 wells, 224 monthly steps и 23 072 expected trajectory
points. В обоих прогонах trajectory validated, CHDD выполнен, schedule записан и
supported-subset parse-back совпал.
Новый artifact дополнительно прошёл Docker runtime и API MAS OFF/MAS ON smoke.

## Текущая матрица

```text
PRODUCT CORE / OPTIMIZER / OFFICIAL CHDD = FROZEN
CONSTRAINT KNOWLEDGE / POST GATE / START = READY
FULL-HORIZON PRODUCT RUNTIME = READY
PACKAGING / SECRET SCAN / EXPERIMENT RECORD = READY
SCENARIO INSPECTOR / EXPLANATION / BOUNDED MAS REVIEW = READY
INITIAL STATE CONTRACT = READY; REAL DYNAMIC STATE = INTEGRATED IN CAMPAIGN LANE
TEAM SURROGATE = PROVISIONAL; FINAL SURROGATE = BLOCKED
HIGH-FIDELITY MODEL Z / ORGANIZER PARITY = BLOCKED
DOCKER BUILD/RUNTIME = VERIFIED WITH READ-ONLY ARTIFACT MOUNT
SUBMISSION = NOT READY
```

## Следующий фактический шаг

Получить real dynamic initial-state evidence, unchanged Model Z parity,
split-labelled evaluation и HF validation. До этих данных не добавляются guessed
limits, MARL, новая physics или новый optimizer; NPV остаётся integration evidence.
## Phase 8 - Campaign preparation - complete

- Реальный/provisional initial state из companion package добавлен отдельным campaign-сценарием: 103 wells, дата `2007-01-01`, state hash `3e6670d81cc99b36951f9e9244dd2f09d79badac9f3c77bed5b110c2157173ba`.
- Канонический `BASELINE_REAL_INITIAL_STATE_V1` выполнен один раз на `team_surrogate`, MAS OFF, seed 42, profile `normal`, budget 2: baseline `5185.243089`, best `5233.225588`, delta `+47.982499`, runtime `15062.82 ms`.
- Full horizon прошёл `23072/23072` trajectory points и `23072/23072` schedule controls parse-back; fidelity остаётся provisional, validation status `NOT_VALIDATION_READY` из-за unknown injection limit.
- Добавлены append-only ledger, atomic campaign state, раздельные incumbent registry, Top-K promotion и OPM replay schemas/records. Imported `n0015` evidence не выдано за локальный replay.
- `aios-track2 replay-opm` теперь использует pinned upstream strict-OPM pipeline; legacy external runner доступен только через явный `--pipeline external`.
- Дополнительный малый MAS ON acceptance остановился на `production_planner`: structured output не прошёл локальную validation после repair; численный campaign baseline остаётся MAS OFF.
- Blind split не открывался и не использовался; long-run search и tuning не запускались.

Файлы и resume-протокол: [autonomous_npv_campaign.md](autonomous_npv_campaign.md).

## Phase 8.6 - Strict OPM replay integration - complete

- Встроен pipeline из upstream commit `1221e3cdfc40e02d3d8e601e22ce8a9ecb5e4eab`: compatibility preparation, product schedule replay, OPM Flow, trajectory export и Official CHDD score.
- `aios-track2 replay-opm` прошёл полный local baseline: 103 wells, 224 scored monthly intervals, Flow `2026.04`, digest `sha256:18c497f6a918c160cd290081d4163abf6e2c349797e18e3b5669c9095044adff`.
- Local strict baseline `BASELINE_REAL_INITIAL_STATE_V1` записан в `experiments/campaign/replays/baseline_local_strict_opm.json`; Official CHDD `11773.948156824054`, Flow `832.503 s`, end-to-end `863.395 s`.
- Record содержит source/archive/deck hashes, compatibility transform и hash, product/replay schedule hash, upstream provenance, image digest и exported label hashes. Organizer originals не изменялись.
- Fidelity остаётся `provisional_strict_opm`. Exact local `n0015` schedule отсутствует, поэтому known-case parity, `verified_high_fidelity` и submission parity не объявлены.

```text
STRICT_OPM_EXECUTABLE = true
STRICT_OPM_KNOWN_CASE_PARITY = false
STRICT_OPM_BASELINE_READY = true
STRICT_OPM_INCUMBENT_READY = false
LONG_RUN_CAMPAIGN_READY = false
HIGH_FIDELITY_MODEL_Z_VERIFIED = false
SUBMISSION_READY = false
```
## Phase 8.7 - Autonomous campaign gates unlocked

- Локальный baseline replay зарегистрирован как `STRICT_OPM_INCUMBENT_V0`; его
  Official CHDD равен `11773.948156824054`, replay schedule SHA256:
  `013A37DEB58409E7D1EEF09DEE90E16FF2242702D212DE40148A9FBB7A34AAC7`.
- Exact surrogate incumbent `BASELINE_REAL_INITIAL_STATE_V1` повторно прошёл
  strict-OPM как `SURROGATE_INCUMBENT_OPM_PHASE87`: CHDD
  `11773.948156824054`, delta `0.0`, uplift `0.0%`, runtime `864.423 s`.
- Promotion verdict: `REJECT`, потому что кандидат равен local strict incumbent.
  Surrogate prediction `+47.982499` сохранён рядом с OPM-confirmed delta `0.0`.
- Known-case parity переведена в optional reproducibility evidence и не блокирует
  campaign; exact local `n0015` schedule по-прежнему отсутствует.
- `max_injection_rate` остаётся `UNKNOWN`; submission и high-fidelity parity не
  объявляются.

```text
STRICT_OPM_EXECUTABLE = true
STRICT_OPM_BASELINE_READY = true
STRICT_OPM_INCUMBENT_READY = true
SURROGATE_INCUMBENT_LOCAL_OPM_REPLAYED = true
SURROGATE_TO_OPM_PROMOTION_LOOP_VERIFIED = true
STRICT_OPM_KNOWN_CASE_PARITY = false
KNOWN_CASE_PARITY_REQUIRED_FOR_CAMPAIGN = false
LONG_RUN_CAMPAIGN_READY = true
HIGH_FIDELITY_MODEL_Z_VERIFIED = false
ORGANIZER_PARITY_VERIFIED = false
SUBMISSION_READY = false
```

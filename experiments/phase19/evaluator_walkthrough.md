# Evaluator walkthrough

Этот runbook рассчитан на чистый checkout Windows, Linux или контейнер. Все
пути передаются приложению как project-relative paths; секреты не нужны для
offline flow.

## 1. Install

Из корня checkout:

```powershell
python -m venv .venv
\.venv\Scripts\python.exe -m pip install -e ".[dev,surrogate]"
```

В Unix используется `.venv/bin/python`. Глобальная установка пакета не нужна.
Для smoke без team artifact достаточно `.[dev]`.

## 2. Artifact

Скопируйте выданный командой artifact в каталог
`artifacts/team_surrogate/<artifact-directory>`, затем выполните:

```powershell
\.venv\Scripts\aios-track2.exe artifacts status
\.venv\Scripts\aios-track2.exe artifacts verify
```

Ожидаемая identity: `wellst-v1-ec95df7f7c95`. Missing, wrong-hash и corrupt
artifact не заменяются другим checkpoint и должны завершаться неуспешно.

## 3. Inspect release state

```powershell
\.venv\Scripts\aios-track2.exe status
\.venv\Scripts\aios-track2.exe opm-capability
```

`status` показывает readiness и внешние blockers. `opm-capability` проверяет
prerequisites и не запускает Flow. В текущем environment strict-OPM Docker
lane может быть executable, но это ещё не organizer-native verification.

## 4. Start UI

```powershell
\.venv\Scripts\aios-track2.exe serve --host 127.0.0.1 --port 8765 --output-root outputs
```

Откройте `http://127.0.0.1:8765`. В UI:

1. выберите approved scenario;
2. выберите `known_stub`, `synthetic_mock` или установленный
   `team_surrogate`;
3. задайте MAS `OFF` для deterministic smoke или `ON` для live MAS;
4. задайте seed, evaluation budget, search width и search profile;
5. нажмите `Run experiment`;
6. проверьте result, evidence level, diagnostics, trace, history и download.

UI показывает `PREDICTED_SURROGATE`, `PROVISIONAL_STRICT_OPM` и
`ORGANIZER_REFERENCE` раздельно. Кнопка H14 запускает отдельный дорогой
pinned-Docker replay и не подменяет predicted result.

## 5. Deterministic CLI smoke

```powershell
\.venv\Scripts\aios-track2.exe optimize `
  --scenario experiments\campaign\configs\baseline_real_initial_state_v1.json `
  --optimization-budget 2 `
  --search-width 2
```

Ожидаемый Phase 18 canonical product evidence:

```text
baseline predicted CHDD = 5185.243088568884
best predicted CHDD     = 5233.225587624789
delta                   = 47.982499055905464
schedule parse-back     = SUPPORTED_SUBSET_PARSED_NOT_PHYSICALLY_REPLAYED
```

Числа считаются текущим `team_surrogate` artifact через Official CHDD и не
являются submission NPV.

## 6. H14 evidence

В верхней части UI и в `GET /api/status` доступен H14-001 evidence summary.
Проверяемые значения:

```text
baseline = 11773.948156824054 M RUB
candidate = 11918.286708230084 M RUB
delta = +144.3385514060301 M RUB
uplift = +1.2259146166052466%
reproductions = 2
absolute_diff = 0.0 M RUB
verification = PROVISIONAL_STRICT_OPM
organizer_native = NOT_CONFIRMED
```

Control explanation: injector well `6`, `RATE 200`, baseline `160/180`,
`186` changed controls over `2007-01-01` -- `2025-08-01`. Economic
decomposition is descriptive Official CHDD reporting, not causal explanation.

## 7. HTTP evaluator probes

```text
GET  /api/status
GET  /api/scenarios
GET  /api/scenarios/baseline-real-initial-state-v1
POST /api/runs
GET  /api/runs/<run_id>
GET  /api/runs/<run_id>/trace
GET  /api/runs/<run_id>/schedule
GET  /api/runs
GET  /api/physical-verifications/capability
```

An outside scenario such as `C:/outside.json` returns
`404 / SCENARIO_NOT_FOUND`. An invalid run id returns `404 / RUN_NOT_FOUND`.
Public responses contain no `POLZA_API_KEY`, absolute repository path or
traceback.

## 8. Docker

Build from the release checkout, not from an unrelated working tree:

```powershell
docker build -t aios-track2:release .
docker run --rm --name aios-track2-release -p 8765:8000 -v "${PWD}\outputs:/app/outputs" aios-track2:release
```

Then check `http://127.0.0.1:8765`, `/api/status` and `/api/scenarios`.
The application listens on container port `8000`; the host port is selectable.
The output mount persists run reports and schedules. The image does not contain
`.env` or artifact weights; install those locally according to the delivery
contract.

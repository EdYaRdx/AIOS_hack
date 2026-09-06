# AIOS Track 2 — Multi-Agent Reservoir Optimization

Многоагентная система для поиска управляющих воздействий на скважины с
помощью trajectory surrogate и официального расчёта чистого дисконтированного
дохода (ЧДД/NPV).

На вход поступает `OptimizationScenario`: baseline schedule, initial state,
horizon, constraints и configuration. MAS формирует bounded scope поиска,
optimizer создаёт численные candidates, `TrajectoryProvider` прогнозирует
trajectory, а `OfficialChddAdapter` оценивает baseline и candidates одним
экономическим authority. На выходе получаются лучший schedule, `RunResult` и
воспроизводимые run artifacts.

| | Текущее состояние |
|---|---|
| **Track** | AIOS 2026 — Track 2 |
| **Цель** | Максимизация NPV/ЧДД при заданных ограничениях |
| **Результат** | `wells_schedule.inc` + `run_report.json` + provenance |
| **Runtime** | Python 3.11/3.12, FastAPI, Polza LLM, optional PyTorch |
| **Статус** | KT2 integrated prototype; WellST — текущий provisional champion |

Короткий актуальный decision matrix: [текущий статус](docs/PROJECT_STATUS.md)
и [release readiness](docs/RELEASE_READINESS.md).

> `known_stub`, `synthetic_mock`, `team_surrogate` и strict OPM дают
> development/provisional evidence. `HIGH_FIDELITY_MODEL_Z_VERIFIED=false`,
> `ORGANIZER_PARITY_VERIFIED=false`, `SUBMISSION_READY=false`.

> Current consolidated evidence: [Phase 18 release status](experiments/phase18/final_status.md)
> and the [authoritative machine-readable claim manifest](experiments/final_claim_manifest.json).

## Идея решения

Ответственности разделены намеренно:

- **MAS / LLM** выбирает направление и область поиска;
- **SearchPlanCompiler** превращает typed intents в исполнимый `SearchPlan`;
- **Optimizer** создаёт конкретные controls и candidates;
- **ConstraintEngine** проверяет controls и сохраняет аудированные repairs;
- **TrajectoryProvider** прогнозирует physical trajectory;
- **TrajectoryValidator** проверяет структуру, покрытие, единицы и provenance;
- **OfficialChddAdapter** считает экономику и является единственным economic
  authority;
- **ModelZScheduleWriter** записывает победивший candidate в
  `wells_schedule.inc`.

LLM не задаёт authoritative rates, не создаёт `Candidate`, не генерирует
trajectory и не вызывает CHDD. Surrogate предсказывает trajectory, но не
выбирает финальный schedule и не считает authoritative NPV.

## Архитектура

```mermaid
flowchart TD
    A[OptimizationScenario] --> B{MAS ON/OFF}
    B --> C[Coordinator]
    B --> D[Production Planner]
    B --> E[Injection Planner]
    C --> F[Typed intents]
    D --> F
    E --> F
    F --> G[SearchPlanCompiler]
    G --> H[Sparse hierarchical optimizer]
    H --> I[CandidateEvaluator]
    I --> J[ConstraintEngine]
    J --> K[TrajectoryProvider]
    K --> L[TrajectoryValidator]
    L --> M[Trajectory constraints]
    M --> N[OfficialChddAdapter]
    N --> O[Candidate ranking]
    O --> P[RunResult]
    P --> Q[wells_schedule.inc]
```

`known_stub` и `synthetic_mock` образуют полностью offline path. Текущий
`team_surrogate` подключает WellST-v1 через ту же provider boundary. MAS может
работать через live Polza, но numerical authority остаётся локальным и
детерминированным.

### Physical confirmation lane

```text
wells_schedule.inc
  -> audited compatibility working copy
  -> OPM Flow 2026.04
  -> provisional trajectory export
  -> Official CHDD
  -> strict-OPM campaign evidence
```

Это наиболее строгая доступная локальная проверка, но не organizer-native
high-fidelity verification: OPM lane использует описанный в
[`strict_opm_replay.md`](docs/strict_opm_replay.md) provisional WOMR/WOMT
conversion path.

## Что работает сейчас

| Область | Факт |
|---|---|
| Product/runtime | Offline CLI, API/UI, stable `RunResult`, artifacts |
| Providers | `known_stub`, `synthetic_mock`, `team_surrogate`, fail-closed `model_z` |
| Surrogate | `wellst-v1-ec95df7f7c95`, `WellST-v1`, provisional pretrain |
| Initial state | 103 wells, `2007-01-01`, `provisional_strict_opm` provenance |
| Strict OPM | Executable local replay, Flow 2026.04, provisional fidelity |
| Campaign | Phase 14: four positive provisional strict-OPM replays; H14-001 incumbent |
| Economic baseline | Official CHDD `11773.948156824054` |
| High fidelity | Model Z unchanged replay and organizer parity not verified |

The Phase 14 incumbent is `H14-001-consensus-injector-6-rate-200` with
`11918.286708230084` M RUB in the provisional local strict-OPM lane. The Phase
9 zero-improvement campaign remains historical evidence, not the current
physical incumbent. Predicted surrogate CHDD and physical strict-OPM results
are separate claim surfaces.

Текущие readiness flags зависят от окружения; источник машинного статуса:

```powershell
.\.venv\Scripts\aios-track2.exe status
```

В текущем локальном snapshot: `experiment_api_ready=true`,
`experiment_ui_ready=true`, `team_surrogate_provider_ready=true`,
`real_surrogate_inference_ready=true`, а `polza_live_smoke_passed=false`,
`real_llm_mas_ready=false`, `real_surrogate_e2e_ready=false`.

## Быстрый старт

Команды выполняются из корня проекта. Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\aios-track2.exe status
```

Linux/macOS используют `.venv/bin/aios-track2`.

### Offline demo и сценарий

```powershell
.\.venv\Scripts\aios-track2.exe demo
.\.venv\Scripts\aios-track2.exe optimize `
  --scenario configs\phase1.known_stub.json
.\.venv\Scripts\aios-track2.exe full-horizon `
  --provider synthetic_mock `
  --output-root outputs\runs
```

Full-horizon path проверяет 103 wells, 224 monthly steps и 23 072 trajectory
points, затем выполняет constraints, Official CHDD, schedule generation и
supported-subset parse-back. Это не Model Z physics verification.

### Текущий provisional surrogate

Установите optional runtime и положите artifact в ignored directory:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev,surrogate]"
.\.venv\Scripts\aios-track2.exe optimize `
  --scenario configs\kt2_surrogate_demo.json
.\.venv\Scripts\aios-track2.exe full-horizon `
  --provider team_surrogate `
  --output-root outputs\runs
```

Ожидаемый локальный путь:

```text
artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/
```

Artifact ID: `wellst-v1-ec95df7f7c95`; dataset:
`model-z-opm-reconciled-plus-pilot-20260902-unique01-04`; fidelity:
`provisional_pretrain`. Adapter проверяет manifest, schema, inventory и hashes;
при отсутствии или несовместимости artifact выполняется typed fail-closed.

Для приёма следующего artifact используется изолированный acceptance workflow
(weights не копируются, ec95 не перезаписывается):

```powershell
\.venv\Scripts\aios-track2.exe surrogate-accept `
  --artifact-path artifacts\team_surrogate\<new-artifact>
```

Stages и promotion gate описаны в
[VNEXT_INTEGRATION_RUNBOOK.md](docs/VNEXT_INTEGRATION_RUNBOOK.md).

### API/UI и Docker

Локальный процесс:

```powershell
.\.venv\Scripts\aios-track2.exe serve `
  --host 127.0.0.1 `
  --port 8765
```

Открыть <http://127.0.0.1:8765/>. UI показывает scenario inspector,
provider/fidelity, baseline/optimized NPV, top candidates, repairs, MAS trace,
optimizer diagnostics, history и download `wells_schedule.inc`.

Docker Desktop:

```powershell
docker build -t aios-track2 .
docker run --rm -p 8765:8000 `
  --env-file .env `
  -v "${PWD}\artifacts:/app/artifacts:ro" `
  -v "${PWD}\outputs:/app/outputs" `
  aios-track2
```

Контейнер слушает порт `8000`, наружу публикуется `8765`. `.env` и weights не
запекаются в image; artifact монтируется read-only.

Основные API endpoints: `GET /api/status`, `GET /api/scenarios`,
`GET /api/providers`, `POST /api/runs`, `GET /api/runs`,
`GET /api/runs/{id}`, `GET /api/runs/{id}/trace` и
`GET /api/runs/{id}/schedule`.

### Live Polza

Live LLM path опционален и требует внешнего API. Конфигурация читается в одной
config boundary из process environment и локального `.env`; environment имеет
приоритет над `.env`:

```powershell
Copy-Item .env.example .env
# вручную добавьте POLZA_API_KEY в .env
.\.venv\Scripts\aios-track2.exe llm-smoke
```

Smoke использует тот же `PolzaLlmProvider`, что и MAS. Ключ не попадает в
scenario, `RunResult`, trace, HTML, API response, logs или package.

## Кампания и текущий baseline

Кампания выполнялась на одном initial state, seed `42`, горизонте
`2007-01-01` — `2025-08-01` (224 месяца), с MAS OFF. Было рассмотрено 9
гипотез `HYP-002`...`HYP-010`; 6 challengers прошли strict-OPM replay, ещё 3
остались screening-only. Подтверждённых улучшений: `0`.

- physical strict-OPM research incumbent: `H14-001-consensus-injector-6-rate-200`, Official CHDD `11918.286708230084`;
- best surrogate screen: `HYP-007`, predicted `5280.50295254361`, strict OPM
  `11629.505352536962`, delta `-144.44280428709135`;
- durable registry pointer: `HYP-010`, он не является лучшим score и не был
  promoted;
- plateau: `true` для текущего surrogate и исследованных search families.

Вывод ограничен observed search region: продолжать tuning на том же surrogate
сейчас менее ценно, чем получить targeted strict-OPM data и обучить vNext.
Это не утверждение глобального физического или численного optimum.

## Документация и handoff

Начальная точка для surrogate-команды:
[`docs/SURROGATE_TEAM_START_HERE.md`](docs/SURROGATE_TEAM_START_HERE.md).
Machine-readable evidence находится в
[`experiments/surrogate_handoff/phase9_campaign_01/`](experiments/surrogate_handoff/phase9_campaign_01/).

Канонические документы:

- [архитектура и authority](docs/aios_architecture.md);
- [runtime architecture](docs/architecture.md);
- [Phase 16 final review and requirements matrix](docs/phase16_final_review.md), historical claim manifest;
- [Phase 18 authoritative release status](experiments/phase18/final_status.md) and [current claim manifest](experiments/final_claim_manifest.json);
- [текущий KT2 status](docs/KT2_STATUS.md);
- [текущий surrogate](docs/KT2_SURROGATE_STATUS.md);
- [strict OPM replay](docs/strict_opm_replay.md);
- [autonomous NPV campaign](docs/autonomous_npv_campaign.md);
- [контракт TrajectoryProvider](docs/trajectory_provider_contract.md);
- [reproducibility и delivery](docs/reproducibility.md);
- [blockers и backlog](docs/blockers.md), [backlog до submission](docs/backlog_to_submission.md).
- [текущий проектный статус](docs/PROJECT_STATUS.md), [release readiness](docs/RELEASE_READINESS.md).

`docs/internal/` — исторический архив research/review/prompts. `docs/organizer/`
и `external/organizer/` — reference/originals; они не редактируются. Старые
snapshot-документы сохраняются для аудита, но текущий статус берётся из README,
`KT2_STATUS.md`, `final_status.md` и START HERE.

## Безопасность и delivery

`.env`, weights, `artifacts/`, generated `outputs/`, caches и build metadata не
коммитятся. Реальный `POLZA_API_KEY` не должен появляться в Git, документации,
логах, traces, reports или frontend. Для проверки delivery:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m compileall -q src tests experiments
.\.venv\Scripts\python.exe -m pip check
git diff --check
.\.venv\Scripts\aios-track2.exe package --output outputs\submission.zip
```

`SUBMISSION_READY=false`, пока не закрыты high-fidelity Model Z, organizer
parity, validation profile и связанные внешние blockers.
## Phase 17: physical verification and artifact delivery

The product path remains surrogate-backed: predicted CHDD is calculated by the
existing provider and `OfficialChddAdapter`. Strict OPM is a separate,
explicitly requested verification lane and never replaces a predicted run or
organizer-native validation.

The tracked H14-001 golden incumbent is replayed with the existing digest-pinned
OPM pipeline:

```powershell
.\.venv\Scripts\aios-track2.exe verify-golden-physical
```

This command accepts no filesystem path from the client. It resolves the
manifest-approved schedule, writes an isolated verification record under
`outputs/physical_verifications/`, and reports `PROVISIONAL_STRICT_OPM` only.
The reference result is `11918.286708230084` M RUB versus the local physical
baseline `11773.948156824054` M RUB; it is not organizer-native Model Z truth.

The UI exposes the same bounded action as **Verify H14-001 with Strict OPM**
when the pinned Docker capability is available. It is intentionally separate
from **Run experiment**.

The minimum `team_surrogate` delivery contract is tracked in
[`experiments/phase17/artifact_manifest.json`](experiments/phase17/artifact_manifest.json).
Weights remain external and ignored by Git. Check them before a canonical
team-surrogate run:

```powershell
.\.venv\Scripts\aios-track2.exe artifacts status
.\.venv\Scripts\aios-track2.exe artifacts verify
```

Known limitations and claim boundaries are recorded in
[`experiments/phase17/README.md`](experiments/phase17/README.md) and the Phase
17 release review.

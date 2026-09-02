# AIOS Track 2 - Multi-Agent Reservoir Optimization

Многоагентная система для поиска управляющих воздействий на скважины с
использованием trajectory surrogate и официального расчёта чистого
дисконтированного дохода (ЧДД/NPV).

Проект принимает `OptimizationScenario` с baseline schedule, начальным
состоянием, горизонтом и ограничениями. MAS формирует ограниченный план
поиска, численный optimizer генерирует кандидатов, `TrajectoryProvider`
возвращает прогноз trajectory, а `OfficialChddAdapter` считает экономику.
Результат - лучший schedule, воспроизводимый `RunResult` и диагностические
артефакты запуска.

| | Текущее состояние |
|---|---|
| **Track** | AIOS 2026 - Track 2 |
| **Цель** | Максимизация NPV/ЧДД при заданных ограничениях |
| **Выход** | `wells_schedule.inc`, `run_report.json`, `manifest.json` |
| **Runtime** | Python 3.11/3.12, FastAPI, Polza API, optional PyTorch |
| **Статус** | KT2 integrated prototype; текущий WellST - provisional |

> **Важно:** `known_stub`, `synthetic_mock` и текущий `team_surrogate` дают
> development/provisional evidence. Они не являются verified high-fidelity
> Model Z simulator и не дают submission NPV.

## Идея решения

Система разделяет планирование, численный поиск, физический прогноз и
экономическую оценку:

- **MAS** выбирает направление и область поиска, но не назначает финальные
  численные rates.
- **SearchPlanCompiler** переводит typed intents в детерминированный
  `SearchPlan` и проверяет, что план исполним текущим optimizer.
- **Optimizer** создаёт конкретные candidates и управляющие воздействия.
- **ConstraintEngine** проверяет controls и сохраняет applied repairs.
- **TrajectoryProvider** прогнозирует физическую trajectory, а
  `TrajectoryValidator` проверяет её структуру, покрытие, единицы и provenance.
- **OfficialChddAdapter** является единственным economic authority для baseline
  и optimized candidate.
- **ModelZScheduleWriter** записывает победивший candidate в
  `wells_schedule.inc`; parser выполняет supported-subset parse-back.

LLM не считает NPV, не создаёт `Candidate`, не вызывает CHDD и не генерирует
trajectory. Surrogate предсказывает trajectory и не выбирает финальный
schedule.

## Архитектура

```mermaid
flowchart TD
    A[OptimizationScenario] --> B{MAS ON/OFF}
    B --> C[Coordinator]
    B --> D[Production Planner]
    B --> E[Injection Planner]
    C --> F[Typed Search Intents]
    D --> F
    E --> F
    F --> G[SearchPlanCompiler]
    G --> H[Sparse Hierarchical Optimizer]
    H --> I[CandidateEvaluator]
    I --> J[ConstraintEngine]
    J --> K[TrajectoryProvider]
    K --> L[TrajectoryValidator]
    L --> M[OfficialChddAdapter]
    M --> N[Candidate Ranking]
    N --> O[RunResult]
    O --> P[wells_schedule.inc]
```

`known_stub` и `synthetic_mock` образуют полностью offline paths. Для локального
inference `team_surrogate` подключает WellST artifact через
`TeamSurrogateTrajectoryProvider`. High-fidelity Model Z simulator и organizer
baseline parity находятся за отдельной verification boundary.

## Быстрый старт

Команды выполняются из корня проекта. Для Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\aios-track2.exe status
```

Linux/macOS используют `.venv/bin/aios-track2` вместо
`.\.venv\Scripts\aios-track2.exe`.

### Offline demo

```powershell
.\.venv\Scripts\aios-track2.exe demo
```

Для сценарного запуска с известным stub provider:

```powershell
.\.venv\Scripts\aios-track2.exe optimize `
  --scenario configs\phase1.known_stub.json
```

Для full-horizon acceptance на масштабе Model Z без high-fidelity simulator:

```powershell
.\.venv\Scripts\aios-track2.exe full-horizon `
  --provider synthetic_mock `
  --output-root outputs\runs
```

Этот путь проверяет 103 скважины, 224 monthly steps, 23 072 trajectory points,
provider contract, constraints, Official CHDD, schedule generation и
supported-subset parse-back. Synthetic result - development signal.

### Provisional surrogate

Установите optional runtime и положите artifact локально. Artifact и веса не
входят в Git:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev,surrogate]"
.\.venv\Scripts\aios-track2.exe optimize `
  --scenario configs\kt2_surrogate_demo.json
```

Текущий artifact:

```text
artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/
```

Идентификатор: `wellst-v1-ec95df7f7c95` (`WellST-v1`), dataset
`model-z-opm-reconciled-plus-pilot-20260902-unique01-04`, fidelity
`provisional_pretrain`. Другой путь задаётся через
`AIOS_TEAM_SURROGATE_ARTIFACT`. Adapter fail-closed проверяет manifest,
schema, inventory и hashes.

Для full-horizon surrogate run:

```powershell
.\.venv\Scripts\aios-track2.exe full-horizon `
  --provider team_surrogate `
  --output-root outputs\runs
```

Новый artifact прошёл direct inference, full-horizon pipeline, trajectory
validation, Official CHDD, schedule parse-back, API/UI и Docker acceptance.
Эти результаты подтверждают интеграцию provider, но не Model Z parity.

### Docker

Dockerfile устанавливает `.[surrogate]`, но не запекает локальный artifact в
image. Для runtime монтируйте каталог artifact read-only:

```powershell
docker build -t aios-track2 .
docker run --rm -p 8765:8000 `
  --env-file .env `
  -v "${PWD}\artifacts:/app/artifacts:ro" `
  -v "${PWD}\outputs:/app/outputs" `
  aios-track2
```

Проверьте <http://127.0.0.1:8765/>. Без mount `team_surrogate` должен
завершиться typed error о недоступном artifact; автоматического fallback на
stub или synthetic нет.

### API и UI

```powershell
.\.venv\Scripts\aios-track2.exe serve `
  --host 127.0.0.1 `
  --port 8765
```

Интерфейс показывает scenario inspector, provider/fidelity, baseline и
optimized NPV, delta, top candidates, constraint status, repairs, MAS trace,
optimizer diagnostics, run history и download `wells_schedule.inc`.

Основные endpoints:

| Метод | Endpoint | Назначение |
|---|---|---|
| `GET` | `/api/status` | readiness и доступность компонентов |
| `GET` | `/api/scenarios` | каталог сценариев |
| `GET` | `/api/scenarios/{id}` | inspector сценария |
| `GET` | `/api/providers` | каталог providers и artifact status |
| `POST` | `/api/runs` | запуск сценария |
| `GET` | `/api/runs` | история запусков |
| `GET` | `/api/runs/{id}` | полный `RunResult` |
| `GET` | `/api/runs/{id}/trace` | sanitized MAS/optimizer trace |
| `GET` | `/api/runs/{id}/schedule` | скачивание schedule |

### Live Polza

Live LLM path является optional и требует внешнего API. Конфигурация читается
в одной config boundary из process environment и локального игнорируемого
`.env`; переменные процесса имеют приоритет:

```powershell
Copy-Item .env.example .env
.\.venv\Scripts\aios-track2.exe llm-smoke
```

В `.env` вручную задаются `POLZA_API_KEY`, `POLZA_BASE_URL`, `POLZA_MODEL`,
`POLZA_PROVIDER`, `POLZA_ROUTING_MODE` и `POLZA_ALLOW_FALLBACKS`. Ключ не
попадает в scenario, `RunResult`, trace, HTML, API response, package или
documentation. Smoke использует тот же `PolzaLlmProvider`, что и live MAS.

## Контракты и границы

### Ограничения

Каждое ограничение имеет knowledge state: `known`, `unknown` или
`not_applicable`. Неизвестный organizer limit не подменяется guessed value:
development run может продолжить расчёт, но получает
`validation_ready=false` и `submission_feasible=false`. После provider
inference отдельный `TrajectoryConstraintEngine` отклоняет известные
post-trajectory violations до CHDD.

`START` разрешён только для well с подтверждённым предыдущим active control.
Исторические control ranges, monthly chronology и sparse conversions остаются
search priors, а не hard constraints. Подробности: [контракт ограничений](docs/constraints.md).

### TrajectoryProvider

Внешний контракт использует только project-owned domain types. `Trajectory` и
`TrajectoryPoint` несут обязательные `wlpr`, `womr`, `wwir`, `bhp`, `thp`,
monthly totals, units, provenance и provider/model/dataset versions; uncertainty
и OOD metadata optional. ML framework types через boundary не проходят.

| Provider | Назначение | Статус |
|---|---|---|
| `known_stub` | Предопределённые trajectories для conformance/E2E | Offline, не physics |
| `synthetic_mock` | Детерминированный development provider | Offline, не Model Z physics |
| `team_surrogate` | WellST trajectory inference | Current provisional artifact |
| `surrogate` | Legacy alias с явным artifact path | Для новых сценариев используйте `team_surrogate` |
| `model_z` | Reserved high-fidelity provider | Fail-closed, не verified |

Подробнее: [контракт `TrajectoryProvider`](docs/trajectory_provider_contract.md)
и [интеграция surrogate](docs/surrogate_integration.md).

### Экономика

Baseline и все candidates проходят через один `CandidateEvaluator` и
`OfficialChddAdapter`. Official CHDD - экономический authority; provider и
neural model не возвращают NPV самостоятельно.

## Артефакты запуска и воспроизводимость

Каждый запуск создаёт в `outputs/runs/<run_id>/`:

```text
run_report.json
manifest.json
wells_schedule.inc
```

`run_report.json` содержит стабильный `RunResult`: baseline/optimized NPV,
delta и uplift, SearchPlan, top candidates, provider provenance, validation и
fidelity, repairs, constraint states, MAS traces, decision explanation,
scenario inspector и performance diagnostics.

Лёгкий experiment record:

```powershell
.\.venv\Scripts\aios-track2.exe experiment `
  --scenario configs\phase1.known_stub.json `
  --experiment-id smoke `
  --provider known_stub `
  --seed 42 `
  --budget 4
```

Для deterministic delivery package:

```powershell
.\.venv\Scripts\aios-track2.exe package `
  --output outputs\submission.zip
```

Packaging использует allowlist, secret scan и SHA-256 manifest. По умолчанию
исключены `.env`, `.git`, `.venv`, `outputs`, caches, checkpoints, weights и
local artifact. Подробности: [воспроизводимость и delivery](docs/reproducibility.md).

## Текущий статус

По состоянию на 2026-09-02:

- product core, optimizer, constraints, `SearchPlanCompiler`, MAS boundary и
  Official CHDD зафиксированы и покрыты regression suite;
- `team_surrogate` технически совместим с текущим runtime и промотирован в
  `current provisional`;
- full-horizon acceptance нового artifact прошёл для 103 wells × 224 months:
  `23,072/23,072` points, CHDD и supported-subset parse-back;
- API/UI, experiment runner и Docker с read-only artifact mount проверены;
- `REAL_INITIAL_STATE_AVAILABLE=true` для отдельного campaign-сценария
  `BASELINE_REAL_INITIAL_STATE_V1`,
  `ORGANIZER_BASELINE_PARITY_VERIFIED=false`,
  `HIGH_FIDELITY_MODEL_Z_VERIFIED=false` и `SUBMISSION_READY=false`.

Текущие NPV для synthetic/provisional provider являются integration evidence.
Они не должны использоваться как organizer-verified Model Z economics.

## Документация

- [Текущий KT2 status](docs/KT2_STATUS.md)
- [Финальный status Phase 7 и readiness flags](docs/final_status.md)
- [KT2 demo script](docs/KT2_DEMO.md)
- [Архитектура runtime](docs/architecture.md)
- [Границы AIOS и authority](docs/aios_architecture.md)
- [Контракты данных](docs/data_contracts.md)
- [Контракт `TrajectoryProvider`](docs/trajectory_provider_contract.md)
- [Интеграция surrogate](docs/surrogate_integration.md)
- [LLM runtime и Polza](docs/llm_runtime.md)
- [Эксперименты](docs/experiments.md)
- [Воспроизводимость и delivery](docs/reproducibility.md)
- [Блокеры и backlog до submission](docs/blockers.md), [backlog](docs/backlog_to_submission.md)
- [Accepted ADR](docs/decisions/README.md)
- [Автономная NPV-кампания](docs/autonomous_npv_campaign.md)

`docs/internal/` содержит архивные research/review/prompts и может описывать
более раннее состояние. `docs/release_snapshot.md` - исторический snapshot.
Organizer originals в `external/organizer/` не редактируются.

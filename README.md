# AIOS Track 2 - Multi-Agent Reservoir Optimization

Многоагентная система для поиска управляющих воздействий на скважины с
использованием surrogate-модели и официального расчёта ЧДД.

Система получает baseline schedule, начальное состояние, горизонт планирования
и ограничения. MAS формирует ограниченный typed intent для поиска, optimizer
перебирает численные controls, а `TrajectoryProvider` прогнозирует физическую
траекторию. Экономический результат рассчитывается через официальный CHDD и
возвращается вместе с лучшим расписанием, provenance и диагностикой запуска.

| | Значение |
|---|---|
| **Track** | AIOS 2026 - Track 2 |
| **Цель** | Максимизация NPV / ЧДД при заданных ограничениях |
| **Вход** | `OptimizationScenario`: baseline schedule, initial state, horizon и config |
| **Runtime** | Python 3.11/3.12, FastAPI, Polza API, optional PyTorch |
| **LLM** | DeepSeek через Polza, если включён live MAS |
| **Выход** | `wells_schedule.inc`, NPV, provenance, traces и `RunResult` |
| **Текущий статус** | KT2 integrated prototype, provisional surrogate |

## Идея решения

В системе разделены планирование, численный поиск, моделирование и экономика:

- **MAS** выбирает направление и область поиска, но не назначает финальные rates.
- **SearchPlanCompiler** превращает typed intents в исполнимый план поиска.
- **Optimizer** создаёт конкретные candidates и управляющие воздействия.
- **ConstraintEngine** проверяет feasibility и фиксирует repairs.
- **TrajectoryProvider** прогнозирует trajectory для candidate.
- **TrajectoryValidator** проверяет структуру, единицы, покрытие и provenance.
- **OfficialChddAdapter** остаётся единственным authority для экономического
  результата.
- Лучший candidate превращается в `wells_schedule.inc` и сохраняется в
  `RunResult`.

LLM не считает NPV, не создаёт `Candidate` напрямую и не генерирует trajectory.
Surrogate предсказывает только физический response и не выбирает финальное
расписание.

## Архитектура

```mermaid
flowchart TD
    A[OptimizationScenario] --> B{MAS}
    B --> C[Coordinator]
    B --> D[Production Planner]
    B --> E[Injection Planner]

    C --> F[Typed Search Intent]
    D --> F
    E --> F

    F --> G[SearchPlanCompiler]
    G --> H[Sparse Hierarchical Optimizer]
    H --> I[CandidateEvaluator]
    I --> J[ConstraintEngine]
    J --> K[TrajectoryProvider]
    K --> L[TeamSurrogateTrajectoryProvider]
    L --> M[TrajectoryValidator]
    M --> N[OfficialChddAdapter]
    N --> O[Candidate Ranking]
    O --> P[RunResult]
    P --> Q[wells_schedule.inc]
```

Текущий MAS является project-owned typed Python runtime поверх Polza. Граница
ответственности сохраняется независимо от транспорта: `SearchPlanCompiler`
остаётся между MAS и optimizer, а `OfficialChddAdapter` остаётся economic
authority.

## Быстрый запуск

### Установка

```powershell
python -m venv .venv
./.venv/Scripts/python.exe -m pip install -e ".[dev,surrogate]"
```

Extra `surrogate` нужен для локального inference через PyTorch. Offline paths
`known_stub` и `synthetic_mock` не требуют `torch`.

### Проверка статуса

```powershell
aios-track2 status
```

Для PowerShell без активированного virtual environment:

```powershell
./.venv/Scripts/aios-track2.exe status
```

### Канонический provisional surrogate demo

Локальный artifact должен находиться в ignored-пути:

```text
artifacts/team_surrogate/model_z_opm_densityfix_wellst_seed42_artifact/
```

Либо путь можно задать через `AIOS_TEAM_SURROGATE_ARTIFACT`. После установки
artifact и extra `surrogate` запустите:

```powershell
aios-track2 optimize --scenario configs/kt2_surrogate_demo.json
```

Каждый запуск создаёт каталог `outputs/runs/<run_id>/`.

### Deterministic development paths

```powershell
aios-track2 optimize --scenario configs/phase1.known_stub.json
aios-track2 demo
```

`known_stub` использует заранее заданные trajectories, а `synthetic_mock` делает
детерминированный development response. Ни один из них не является физикой
Model Z.

### API и UI

```powershell
aios-track2 serve --host 127.0.0.1 --port 8765
```

Откройте <http://127.0.0.1:8765/>. Команда `serve` по умолчанию использует порт
`8000`; Dockerfile также запускает приложение на `0.0.0.0:8000`.

UI и API доступны для offline experiment flow: scenario/provider catalog,
запуски, baseline и optimized NPV, top candidates, traces, optimizer
diagnostics, run history и скачивание `wells_schedule.inc`.

### Live Polza smoke

Конфигурация загружается из process environment и локального игнорируемого
`.env`, приоритет имеют переменные процесса. Шаблон находится в `.env.example`:

```powershell
Copy-Item .env.example .env
aios-track2 llm-smoke
```

Smoke-проверка использует текущий `PolzaLlmProvider` и проверяет config, model
availability, completion, structured JSON, tool call, continuation и локальную
schema validation. Реальный ключ не хранится в scenario, отчёте, trace, HTML или
API response.

## Провайдеры trajectory

| Provider | Назначение | Ограничение |
|---|---|---|
| `known_stub` | Предопределённые trajectories для deterministic tests | Не Model Z physics |
| `synthetic_mock` | Детерминированная synthetic trajectory | Не Model Z physics |
| `team_surrogate` | WellST-v1 inference adapter команды | `provisional_pretrain`, нужен локальный artifact и `torch` |
| `model_z` | Интерфейс high-fidelity Model Z | Сейчас fail-closed, verified runtime отсутствует |

`surrogate` сохраняется как legacy alias для конфигураций с явным artifact path;
для новых сценариев используйте `team_surrogate`.

### Текущий surrogate artifact

Подключённый `WellST-v1` artifact имеет следующие зафиксированные параметры:

```text
artifact_id      = wellst-v1-48c39a794613
dataset_version  = model-z-opm-provisional-densityfix
fidelity         = provisional_pretrain
seed             = 42
target_schema    = aios.track2.trajectory-targets.v1
```

Provider возвращает targets `wlpr`, `womr`, `wwir`, `bhp`, `thp`,
`monthly_liquid`, `monthly_oil`, `monthly_injection`. Артефакт прогнозирует
trajectory, а не NPV. Его weights не входят в Git и не запекаются в Docker image;
для контейнера artifact монтируется отдельно read-only.

## Конфигурация сценария

JSON-файлы из `configs/` загружаются в canonical `OptimizationScenario`. В нём
задаются:

- baseline schedule и initial state;
- evaluation и optimization horizon;
- constraint profile;
- trajectory provider и его настройки;
- optimizer, risk и MAS config;
- output и artifact configuration.

Основные примеры:

```text
configs/kt2_surrogate_demo.json
configs/phase1.known_stub.json
configs/demo.synthetic.json
configs/default.json
```

Для Polza используются project-owned переменные:

```text
POLZA_API_KEY=
POLZA_BASE_URL=https://polza.ai/api/v1
POLZA_MODEL=deepseek/deepseek-v4-flash-0731
POLZA_PROVIDER=fireworks
POLZA_ROUTING_MODE=auto
POLZA_ALLOW_FALLBACKS=true
```

Секреты должны оставаться только в `.env`; файл игнорируется Git.

## Результат запуска

Для каждого `run_id` runtime сохраняет:

```text
outputs/runs/<run_id>/
  run_report.json
  manifest.json
  wells_schedule.inc
```

`run_report.json` содержит стабильные поля `RunResult`, в том числе:

- `baseline_npv_m`, `optimized_npv_m`, `delta_npv_m` и `uplift_percent`;
- выбранный provider и его provenance;
- trajectory/validation status;
- top candidate summaries и optimizer diagnostics;
- constraint violations и audited repairs;
- MAS agent traces;
- путь и parse-back status для schedule artifact.

Официальный CHDD используется и для baseline, и для optimized candidate. Значения
NPV, полученные через provisional surrogate, являются predicted CHDD signal и не
являются подтверждённым Model Z submission result.

## API surface

При запуске `serve` доступны:

| Метод | Endpoint | Назначение |
|---|---|---|
| `GET` | `/api/status` | Компоненты, провайдеры и блокеры |
| `GET` | `/api/scenarios` | Каталог JSON-сценариев |
| `GET` | `/api/providers` | Каталог trajectory providers |
| `GET` | `/api/llm/models` | Configured model и routing metadata |
| `POST` | `/api/runs` | Запуск experiment |
| `GET` | `/api/runs` | Run history |
| `GET` | `/api/runs/{run_id}` | Полный `RunResult` |
| `GET` | `/api/runs/{run_id}/trace` | Agent trace |
| `GET` | `/api/runs/{run_id}/schedule` | Download `wells_schedule.inc` |

## Что проверено

Последний зафиксированный offline MAS-OFF запуск с `team_surrogate`:

```text
baseline_npv_m       = 26.27111324503103
optimized_npv_m      = 26.793632537225776
delta_npv_m          = 0.5225192921947439
trajectory_validated = true
validation_ready     = true
schedule_parseback   = true
provider_calls       = 8
```

Это воспроизводимый provisional signal для текущего локального artifact, а не
утверждение о high-fidelity Model Z или готовности submission.

## Текущие ограничения

- Unchanged high-fidelity Model Z и OPM Flow/PINCHREG replay не подтверждены.
- Метрики текущего artifact не имеют однозначно обозначенного train/development
  split; blind set не использовался для model selection.
- Supported `wells_schedule.inc` subset и parse-back не означают полной Eclipse
  semantics.
- Текущий повтор live MAS/Polza был заблокирован локальным HTTPS transport;
  предыдущая Phase 4 acceptance сохранена как историческое evidence.
- Docker build/runtime на машине проверки не подтверждены из-за отсутствующего
  Docker Desktop Linux engine.
- `HIGH_FIDELITY_MODEL_Z_VERIFIED = false` и `SUBMISSION_READY = false`.

Полная матрица фактов находится в [KT2 status](docs/KT2_STATUS.md), а детали
artifact и его ограничений в [статусе surrogate](docs/KT2_SURROGATE_STATUS.md).

## Readiness flags

Зафиксированный текущий status snapshot:

```text
CURRENT_PRODUCT_PRESERVED = true
SURROGATE_UPSTREAM_AUDITED = true
SURROGATE_ARTIFACT_AVAILABLE = true
SURROGATE_ARTIFACT_VALIDATED = true
SURROGATE_CODE_READY = true
TEAM_SURROGATE_PROVIDER_READY = true
REAL_SURROGATE_INFERENCE_READY = true
REAL_SURROGATE_E2E_READY = true  # MAS-OFF evidence
KT2_AIOS_READY = true
KT2_LLM_READY = true              # предыдущая Phase 4 acceptance
KT2_SURROGATE_EVIDENCE_READY = true
KT2_PIPELINE_READY = true         # provisional offline pipeline
KT2_DOCKER_READY = false
KT2_CHDD_READY = true
KT2_ORGANIZER_CHDD_VERIFIED = false
HIGH_FIDELITY_MODEL_Z_VERIFIED = false
SUBMISSION_READY = false
KT2_READY_TO_PRESENT = false
```

`KT2_LLM_READY` отражает предыдущую live acceptance; текущий повтор требует
восстановления Polza HTTPS transport. Это не меняет offline readiness проекта.

## Проверки

```powershell
python -m pytest -q
python -m compileall -q src tests experiments
python -m pip check
git diff --check
```

Последний полный regression result: `100 passed`; compileall, pip check и
`git diff --check` проходят.

## Docker

```powershell
docker build -t aios-track2 .
docker run --rm -p 8000:8000 aios-track2
```

Image содержит runtime и organizer CHDD/Model Z schedule originals, но не
содержит локальный surrogate artifact. Для `team_surrogate` artifact нужно
подключить отдельно в `/app/artifacts/team_surrogate/...`.

## Документация

- [Навигация по документации](docs/README.md)
- [Архитектура AIOS](docs/aios_architecture.md)
- [Сценарий демонстрации KT2](docs/KT2_DEMO.md)
- [Статус KT2](docs/KT2_STATUS.md)
- [Статус surrogate](docs/KT2_SURROGATE_STATUS.md)
- [Контракт интеграции surrogate](docs/surrogate_integration.md)
- [Текущий финальный статус](docs/final_status.md)
- [Прогресс проекта](docs/progress.md)

`external/organizer/` содержит authoritative originals и не изменяется. Архив
исследований и reviews находится в `docs/internal/` и не является источником
текущих readiness flags.

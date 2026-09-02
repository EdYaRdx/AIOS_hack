# AIOS Track 2 - Multi-Agent Reservoir Optimization

Многоагентная система для поиска управляющих воздействий на скважины с
использованием заменяемого `TrajectoryProvider` и официального расчёта ЧДД.

На вход подаётся `OptimizationScenario`: baseline schedule, начальное состояние,
горизонты, профиль ограничений, provider, настройки MAS и optimizer. MAS выбирает
область поиска, численный optimizer создаёт конкретные controls, provider
возвращает trajectory, а `OfficialChddAdapter` считает экономику. На выходе
сохраняются лучший schedule, NPV/ЧДД, provenance и диагностический отчёт.

| | Значение |
|---|---|
| **Track** | AIOS 2026 - Track 2 |
| **Цель** | Максимизация NPV/ЧДД при заданных ограничениях |
| **Результат** | `wells_schedule.inc`, `run_report.json`, `manifest.json` |
| **Runtime** | Python 3.11/3.12, FastAPI, Polza API, optional PyTorch |
| **Статус** | KT2 integrated prototype; текущий surrogate - provisional |

## Идея решения

- **MAS** выбирает направление поиска и typed scope, но не назначает финальные rates.
- **SearchPlanCompiler** переводит intents в детерминированный `SearchPlan`.
- **Optimizer** создаёт конкретные candidates и численные управляющие воздействия.
- **ConstraintEngine** проверяет control feasibility и сохраняет repairs.
- **TrajectoryProvider** прогнозирует физическую trajectory; `TrajectoryValidator`
  проверяет её структуру, единицы и provenance.
- **OfficialChddAdapter** является единственным экономическим authority для baseline
  и optimized candidate.
- Лучший candidate записывается в `wells_schedule.inc` и возвращается как `RunResult`.

LLM не считает NPV, не создаёт `Candidate`, не вызывает CHDD и не генерирует
trajectory. Surrogate предсказывает только trajectory и не выбирает финальный schedule.

## Архитектура

```mermaid
flowchart TD
    A[OptimizationScenario] --> B{MAS ON/OFF}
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
    K --> L[TrajectoryValidator]
    L --> M[OfficialChddAdapter]
    M --> N[Candidate Ranking]
    N --> O[RunResult]
    O --> P[wells_schedule.inc]
```

`known_stub` и `synthetic_mock` образуют полностью offline deterministic paths.
`team_surrogate` подключает локальный WellST artifact через
`TeamSurrogateTrajectoryProvider`. High-fidelity Model Z simulator и organizer
baseline parity остаются отдельными внешними проверками.

## Быстрый старт

```powershell
python -m venv .venv
./.venv/Scripts/python.exe -m pip install -e ".[dev]"
aios-track2 status
```

### Offline run

```powershell
aios-track2 optimize --scenario configs/phase1.known_stub.json
aios-track2 demo
```

Полный масштаб Model Z schedule без high-fidelity simulator:

```powershell
aios-track2 full-horizon --provider synthetic_mock --output-root outputs/runs
```

Команда проверяет 103 скважины, 224 monthly steps, provider contract, Official
CHDD, генерацию schedule и supported-subset parse-back. Synthetic result является
development signal, а не verified Model Z NPV.

### Provisional surrogate

Для локального inference нужен optional extra и artifact, который не входит в Git:

```powershell
./.venv/Scripts/python.exe -m pip install -e ".[dev,surrogate]"
aios-track2 optimize --scenario configs/kt2_surrogate_demo.json
```

Ожидаемый путь artifact:

```text
artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/
```

Альтернативный путь задаётся через `AIOS_TEAM_SURROGATE_ARTIFACT`. Artifact
проверяется fail-closed по manifest, schema, hashes и inventory; его fidelity
`provisional_pretrain` не означает high-fidelity Model Z verification.

### API и UI

```powershell
aios-track2 serve --host 127.0.0.1 --port 8765
```

Откройте <http://127.0.0.1:8765/>. Интерфейс показывает scenario inspector,
provider/fidelity, baseline и optimized NPV, delta, top candidates, constraint
status, repairs, MAS trace, optimizer diagnostics, history и download
`wells_schedule.inc`.

Основные endpoints: `GET /api/status`, `GET /api/scenarios`,
`GET /api/scenarios/{id}`, `GET /api/providers`, `POST /api/runs`,
`GET /api/runs`, `GET /api/runs/{id}`, `GET /api/runs/{id}/trace` и
`GET /api/runs/{id}/schedule`.

### Live Polza

Секреты читаются единой config boundary из process environment и локального
игнорируемого `.env`; process environment имеет приоритет. Шаблон:

```powershell
Copy-Item .env.example .env
aios-track2 llm-smoke
```

В `.env` вручную задаются `POLZA_API_KEY`, `POLZA_BASE_URL`, `POLZA_MODEL`,
`POLZA_PROVIDER`, `POLZA_ROUTING_MODE` и `POLZA_ALLOW_FALLBACKS`. Реальный ключ
не попадает в scenario, `RunResult`, trace, HTML, API response, package или docs.

## Контракт ограничений

Каждое ограничение имеет knowledge state: `known`, `unknown` или
`not_applicable`. Неизвестный organizer limit не считается silently feasible:
development run может продолжить расчёт, но получает `validation_ready=false` и
`submission_feasible=false`. После provider inference работает отдельный
`TrajectoryConstraintEngine`; известная post-trajectory violation отклоняется до
вызова CHDD.

`START` разрешён только для well с подтверждённым предыдущим active control.
Исторические control ranges и статистика неизменных monthly controls используются
только как search priors, а не как hard constraints. Подробности: [контракт
ограничений](docs/constraints.md).

## TrajectoryProvider

Наружу provider возвращает только project-owned domain types: `Trajectory` и
`TrajectoryPoint` с обязательными `wlpr`, `womr`, `wwir`, `bhp`, `thp`, monthly
totals, units, provenance, provider/model/dataset versions и optional
uncertainty/OOD metadata. ML framework types наружу не выдаются.

| Provider | Назначение | Ограничение |
|---|---|---|
| `known_stub` | Предопределённые trajectories для conformance/E2E tests | Не reservoir physics |
| `synthetic_mock` | Детерминированный development provider | Не Model Z physics |
| `team_surrogate` | WellST trajectory inference | Provisional artifact, нужен PyTorch и artifact |
| `surrogate` | Legacy alias с явным artifact path | Для новых сценариев используйте `team_surrogate` |
| `model_z` | Зарезервированный high-fidelity provider | Fail-closed, verified runtime отсутствует |

## Run artifacts

Каждый запуск сохраняется в `outputs/runs/<run_id>/`:

```text
run_report.json
manifest.json
wells_schedule.inc
```

`run_report.json` содержит стабильную схему `RunResult`: baseline/optimized NPV,
delta и uplift, provider provenance, validation/fidelity, top candidates, repairs,
constraint states, SearchPlan, MAS traces, decision explanation, scenario
inspector и performance diagnostics. Baseline и optimized candidate проходят через
один и тот же `OfficialChddAdapter`.

Для воспроизводимых небольших запусков:

```powershell
aios-track2 experiment --scenario configs/phase1.known_stub.json --experiment-id smoke --provider known_stub --seed 42 --budget 4
```

Запись сохраняется как `record.json` и `records.csv`. Полный delivery package:

```powershell
aios-track2 package --output outputs/submission.zip
```

Packaging использует deterministic allowlist, secret scan, SHA-256 manifest и не
включает `.env`, `.git`, `.venv`, outputs, checkpoints или weights по умолчанию.
Подробная процедура: [воспроизводимость и delivery](docs/reproducibility.md).

## Текущий статус

Работают и проверяются offline: canonical scenario loading, sparse optimizer,
explicit constraint knowledge, post-trajectory gate, bounded MAS domain boundary,
Official CHDD authority, current provisional surrogate adapter, full-horizon
product path, scenario inspector, result explanation, experiment record/export,
Docker runtime и clean package. Новый artifact `wellst-v1-ec95df7f7c95` использует
17 static features и проходит full-horizon parse-back `23,072/23,072`.

Не следует трактовать текущий provisional surrogate signal как submission result.
Остаются внешние проверки unchanged Model Z/OPM Flow/PINCHREG, organizer baseline
parity, real dynamic initial state и final surrogate validation. Текущий artifact
остаётся provisional и не является submission NPV.

## Документация

- [KT2 status](docs/KT2_STATUS.md)
- [финальный статус и flags](docs/final_status.md)
- [архитектурные границы](docs/aios_architecture.md)
- [контракты данных](docs/data_contracts.md)
- [интеграция surrogate](docs/surrogate_integration.md)
- [экспериментальный workflow](docs/experiments.md)
- [воспроизводимость и package](docs/reproducibility.md)
- [Accepted ADR](docs/decisions/README.md)

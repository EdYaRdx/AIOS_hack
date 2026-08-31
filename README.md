# AIOS Track 2

## О проекте

Репозиторий содержит воспроизводимый runtime для constrained optimization
управления скважинами: MAS формирует ограниченный план поиска, numerical
optimizer создаёт candidates, trajectory provider прогнозирует response, а
официальный CHDD организаторов считает экономику.

Phase 5 добавляет реальный, но **предварительный**
`TeamSurrogateTrajectoryProvider` для артефакта WellST-v1. Модель предсказывает
только physical/operational trajectories и не владеет optimizer, MAS,
constraints, economics или выбором финального schedule.

## Канонический поток

```text
OptimizationScenario
    -> MAS ON/OFF и typed search intent
    -> SearchPlanCompiler
    -> sparse hierarchical optimizer
    -> ConstraintEngine
    -> TeamSurrogateTrajectoryProvider
    -> TrajectoryValidator
    -> CandidateEvaluator
    -> официальный CHDD
    -> лучший candidate / RunResult
    -> wells_schedule.inc
```

Predicted NPV — экспериментальный сигнал, а не submission claim. Текущий
артефакт имеет fidelity `provisional_pretrain`; verified high-fidelity Model Z
и submission readiness не заявляются.

## Authority и ответственность

- MAS формирует bounded typed intents и traces.
- `SearchPlanCompiler` переводит intents в исполнимый scope поиска.
- Optimizer создаёт конкретные controls и candidates.
- `ConstraintEngine` проверяет feasibility и фиксирует repairs.
- `TrajectoryProvider` возвращает только типизированную trajectory.
- `TrajectoryValidator` проверяет coverage, finite values, units, provenance и
  structural mode masks.
- `OfficialChddAdapter` остаётся единственным economic authority.
- `ModelZScheduleWriter` создаёт schedule artifact поддерживаемого subset.

## Trajectory providers

`known_stub` и `synthetic_mock` — deterministic development providers, а не
Model Z physics. `team_surrogate` — подключённый предварительный WellST
adapter. `model_z` остаётся fail-closed, пока unchanged organizer Model Z не
пройдёт проверенный high-fidelity запуск.

Локальный артефакт устанавливается вне Git в:

```text
artifacts/team_surrogate/model_z_opm_densityfix_wellst_seed42_artifact/
```

или задаётся через `AIOS_TEAM_SURROGATE_ARTIFACT`. Обязательные файлы, hashes и
ограничения описаны в [контракте surrogate](docs/surrogate_integration.md).

## Установка

Поддерживаются Python 3.11 и 3.12. Offline tests не требуют `torch`; для
локального inference используйте optional extra:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev,surrogate]"
```

Без extra `surrogate` попытка создать provider завершается typed ошибкой
`SURROGATE_RUNTIME_UNAVAILABLE`.

## Основные команды

Проверить статус компонентов и внешние блокеры:

```powershell
.\.venv\Scripts\aios-track2.exe status
```

Запустить канонический provisional surrogate demo:

```powershell
.\.venv\Scripts\aios-track2.exe optimize --scenario configs\kt2_surrogate_demo.json
```

Запустить deterministic development path:

```powershell
.\.venv\Scripts\aios-track2.exe optimize --scenario configs\phase1.known_stub.json
```

Проверить live Polza integration при настроенном `.env`:

```powershell
.\.venv\Scripts\aios-track2.exe llm-smoke
```

Запустить API/UI:

```powershell
.\.venv\Scripts\aios-track2.exe serve --host 127.0.0.1 --port 8765
```

Откройте `http://127.0.0.1:8765/`. API предоставляет status, scenario/provider
catalog, runs, history, traces, reports и download schedule.

## Конфигурация

JSON-сценарий загружается в canonical `OptimizationScenario`. В
`configs/kt2_surrogate_demo.json` задан source-backed четырёхмесячный Model Z
schedule window и явное demo-only initial state с нулевыми dynamic values:
артефакт не содержит initial observation snapshot. Скважины без WCON history
до начала окна явно получают `SHUT` согласно конфигурации.

Секреты не хранятся в scenario. Polza settings читаются через единую config
boundary из process environment и игнорируемого `.env`. `POLZA_API_KEY` не
попадает в reports, traces, HTML, API responses или artifacts.

## Результаты и provenance

Каждый run сохраняется в `outputs/runs/<run_id>/`:

- `run_report.json` со стабильными RunResult-полями;
- `manifest.json` с hashes конфигурации и evidence;
- `wells_schedule.inc`;
- baseline/optimized/delta CHDD, top candidates, repairs, diagnostics,
  provider provenance и MAS traces.

Generated outputs, checkpoints, model artifacts и secrets игнорируются Git.
Organizer originals в `external/organizer/` не изменяются.

## Текущая готовность

| Область | Состояние |
|---|---|
| Текущий product и authority boundaries | `READY` |
| Core, optimizer и официальный CHDD | `READY` |
| Live LLM/MAS | `READY` по предыдущей acceptance; текущий повтор зависит от сети |
| Experiment API/UI | `READY` |
| Код team surrogate | `READY` |
| Provisional artifact inference | `READY` при наличии артефакта и `torch` |
| Provisional MAS-OFF E2E | `READY` |
| Unchanged high-fidelity Model Z | `BLOCKED` |
| Финальный surrogate | `NOT READY` |
| Submission | `NOT READY` |

Подробная матрица и фактические ограничения: [KT2 status](docs/KT2_STATUS.md),
[surrogate status](docs/KT2_SURROGATE_STATUS.md) и [финальный статус](docs/final_status.md).

## Проверки

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m compileall -q src tests experiments
.\.venv\Scripts\python.exe -m pip check
git diff --check
```

## Документация

Навигация и правила чтения документов находятся в [docs/README.md](docs/README.md).
Accepted ADR сохраняются как история решений. `docs/internal/**` — архив
research/review/prompt evidence и не источник текущих readiness flags.

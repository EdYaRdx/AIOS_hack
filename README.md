# AIOS Track 2

## Задача

Проект исследует риск-ориентированную оптимизацию управления добывающими и
нагнетательными скважинами для AIOS Hackathon Track 2. На вход подаются
типизированное состояние месторождения, базовое расписание и настройки
сценария. На выходе получается проверенный в поддерживаемом подмножестве
расписания кандидат, экономический отчёт и диагностические артефакты.

Текущая версия демонстрирует offline-интеграцию на deterministic
synthetic/mock providers. Она не выдаёт подтверждённый результат Model Z.

## Архитектура

```text
Input / OptimizationScenario
              |
              v
       ScenarioBrief
              |
              v
   Future MAS / LLM (optional)
              |
              v
       Agent Intents
              |
              v
     SearchPlanCompiler
              |
              v
          SearchPlan
              |
              v
 Sparse Hierarchical Optimizer
              |
              v
       CandidateEvaluator
          |            |
          v            v
 ConstraintEngine  TrajectoryProvider
                         |
                      Surrogate
                         |
                         v
                   Official CHDD
                         |
                         v
                      RunResult
                         |
                         v
                 wells_schedule.inc

Будущее, сейчас не подключено:
DeepSeek Harness -> MCP -> AiosAgentTools
```

Численные rates задаёт optimizer. Provider предсказывает trajectory.
`ConstraintEngine` отвечает за ограничения проекта, а официальный CHDD остаётся
экономическим авторитетом. LLM не рассчитывает NPV и не обходит эти границы.

## Что реализовано

- Единственный редактируемый Python-источник: `src/aios_track2/`.
- Типизированные модели `FieldState`, `ControlSchedule`, `Trajectory`,
  `Candidate`, `ConstraintReport` и `CandidateEvaluation`.
- Поддерживаемый parser/writer Model Z для `WELSPECS`, `DATES`, `WCONPROD`,
  `WCONINJE`, `WELOPEN` с аудитом same-date command events.
- `TrajectoryProvider` contract, `KnownStubTrajectoryProvider` и
  `SyntheticDeclineProvider` без фиктивной reservoir physics.
- JSON `OptimizationScenario`, provider factory и CLI
  `aios-track2 optimize --scenario <path>`.
- Sparse hierarchical beam search с plateau, region, cache, dedup, budget,
  seed и независимыми producer/injector regional actions.
- Официальный `OfficialChddAdapter`; baseline и optimized считаются одной и
  той же economic authority.
- `RunResult` / `OptimizationRunReport` со стабильным JSON, top-K, repairs,
  traces, provenance, diagnostics и parse-back.
- Offline coordinator, типизированные MAS intents и transport-neutral facade.
- Локальный stdlib status/demo API.

## Текущий статус

Ядро и offline-интеграция готовы для ревью: `CORE_INTEGRATION_READY = true`.
Sparse optimizer и доменный boundary для будущего harness реализованы.
`REAL_SURROGATE_READY`, `REAL_LLM_MAS_READY`, `MCP_READY` и high-fidelity Model Z
пока не готовы.

## Что пока не реализовано

- Подключение Polza.ai, DeepSeek Harness, MCP и live LLM.
- Обученный и проверенный на Model Z surrogate.
- Успешный unchanged-Model-Z запуск в authoritative simulator.
- Полный machine-readable набор organizer validation constraints.
- UI для редактирования сценария, сравнения runs и просмотра всех diagnostics.

## Структура репозитория

```text
src/aios_track2/       единственный редактируемый Python-источник
tests/                 тесты проекта
configs/               конфигурации сценариев и demo
experiments/           воспроизводимые synthetic эксперименты
docs/                  каноническая документация, решения и статус
docs/internal/         внутренняя история research/review, не канон
external/organizer/    сохранённые organizer originals
```

`build/`, `dist/`, `*.egg-info/`, `.venv/`, cache и `outputs/` являются
генерируемыми файлами и не должны редактироваться или коммититься.

## Установка

Требуется Python 3.11 или 3.12:

```powershell
python -m venv .venv
.\\.venv\\Scripts\\python.exe -m pip install -e ".[dev]"
```

## Запуск тестов

```powershell
.\\.venv\\Scripts\\python.exe -m pytest -q
.\\.venv\\Scripts\\python.exe -m compileall -q src tests experiments
.\\.venv\\Scripts\\python.exe -m pip check
```

## Запуск known-stub

```powershell
.\\.venv\\Scripts\\aios-track2.exe optimize --scenario configs\\phase1.known_stub.json
```

Команда создаёт `outputs/runs/<run_id>/` с `run_report.json`, manifest и
provisional `wells_schedule.inc`.

## Запуск synthetic demo

```powershell
.\\.venv\\Scripts\\aios-track2.exe demo
```

## Запуск optimization scenario

```powershell
.\\.venv\\Scripts\\aios-track2.exe optimize --scenario <path-to-scenario.json>
```

Успешный runtime сейчас разрешён для `known_stub` и `synthetic_mock`.
`surrogate` завершается как unavailable, а `model_z` fail-closed.

## API / UI

```powershell
.\\.venv\\Scripts\\aios-track2.exe serve --host 127.0.0.1 --port 8000
```

Локальная страница показывает status и запускает synthetic demo через
`GET /api/status` и `POST /api/demo`. Это smoke UI, а не submission UI.

## Организаторские материалы

`docs/organizer/` и `external/organizer/` содержат материалы, предоставленные
организаторами. Они сохранены для private team use и не должны публиковаться
без подтверждённого права на redistribution. Официальный CHDD адаптируется,
но его исходники не изменяются.

## Ограничения текущей версии

- `BLK-001`: нет verified authoritative simulator path для unchanged Model Z.
- `BLK-005`: нет verified Model Z trajectory labels для surrogate.
- Часть organizer limits остаётся unknown/unconfigured.
- Spatial regions являются группировкой поиска, а не доказанной
  hydrodynamic connectivity.
- Риск-штрафы и Model Z quality metrics не calibrated.

`synthetic/stub CHDD != Model Z verified NPV.`

## Воспроизводимость

Offline runs детерминированы для фиксированных версии Python, конфигурации и
seed. Артефакты сохраняются в `outputs/` и игнорируются Git. У каждой
trajectory есть provenance, а у run есть manifest и стабильный JSON report.

## Безопасность экономических заявлений

Официальный CHDD является authority только для переданных ему данных. Это не
делает synthetic или predicted trajectory подтверждённой физикой Model Z.
Называть значение Model Z NPV можно только после verified high-fidelity run и
organizer validation.

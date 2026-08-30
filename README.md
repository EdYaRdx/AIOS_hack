# AIOS Track 2

## Phase 4D pre-surrogate hardening

The current runtime includes a typed SearchPlan executability check and one
deterministic rate fallback for schema-valid but non-executable MAS plans.
Requested and effective scopes, fallback reason, repairs, candidate-family
counts, profile, and historical-prior provenance are retained in reports.

Historical Model Z controls are exposed through `HistoricalSearchPriors` and
the reproducible `experiments/analyze_model_z_control_history.py` utility.
They are proposal priors only, not hard constraints or physics validation.

The default search profile is `normal`:

```text
producer: +/-5, +/-10
injector: +/-5, +/-10, +/-15, +/-20
```

`conservative` and `wide` are configuration-driven alternatives. The
trajectory provider, ConstraintEngine, and official CHDD authority are
unchanged. The first real surrogate experiment plan is documented in
`docs/first_surrogate_experiments.md`; no real surrogate is registered yet.

## Назначение

AIOS Track 2 solution: масштабируемая multi-agent system с границей
trajectory-provider для будущей neural/surrogate модели и официальной CHDD
оценкой управления добывающими и нагнетательными скважинами.

Текущий snapshot является pre-surrogate integration release. Он доказывает
wiring, authority boundaries, воспроизводимость и live MAS path, но не
подтверждает физику Model Z или submission NPV.

## Текущая архитектура

```text
UI / CLI / API
       |
       v
OptimizationScenario
       |
       v
MAS ON/OFF
       |
       +--> live: Production Planner + Injection Planner + Coordinator
       |             |
       |             v
       |       typed intents / decision
       |
       +--> offline: deterministic coordinator
                     |
                     v
             SearchPlanCompiler
                     |
                     v
        Sparse Hierarchical Optimizer
                     |
                     v
              CandidateEvaluator
                     |
       +-------------+-------------+
       v                           v
ConstraintEngine           TrajectoryProvider
                                   |
                            TrajectoryValidator
                                   |
                             Official CHDD
                                   |
                                RunResult
                                   |
                         wells_schedule.inc
```

Numerical rates создаёт optimizer. `TrajectoryProvider` возвращает trajectory
через project-owned contract. `ConstraintEngine`, `TrajectoryValidator` и
official CHDD остаются deterministic authority. LLM не задаёт final rates,
NPV или constraint truth.

## Что делает MAS

LLM agents:

- интерпретируют bounded scenario context;
- формируют typed production/injection search intents;
- координируют scope и приоритет поиска;
- оставляют проверяемый trace.

LLM не:

- рассчитывает NPV напрямую;
- заменяет official CHDD;
- мутирует authoritative numerical state;
- обходит constraints;
- создаёт `Candidate` или trajectory;
- подменяет optimizer или заявляет simulator truth.

## Текущий статус

| Область | Статус |
|---|---|
| Numerical runtime hardened | `true` |
| Core integration | `true` |
| Sparse hierarchical optimizer | `true` |
| Official CHDD boundary | `true` |
| Live LLM provider | `true` |
| Polza live smoke | `true` |
| Real LLM MAS runtime | `true` |
| Experiment API | `true` |
| Experiment UI | `true` |
| Team surrogate slot | `true` |
| Real surrogate | `false` |
| High-fidelity Model Z verified | `false` |
| Submission ready | `false` |

Live acceptance использует модель
`deepseek/deepseek-v4-flash-0731`, `routing_mode=auto` и
`allow_fallbacks=true`. В успешных вызовах фактический route был
`openrouter`, при configured provider preference `fireworks`; route сохраняется
в provenance. `reasoning=none` используется для трёх текущих MAS ролей.

## Быстрый запуск

Требуется Python 3.11 или 3.12:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

Проверка локальной конфигурации и блокеров:

```powershell
.\.venv\Scripts\aios-track2.exe status
```

Live Polza smoke:

```powershell
.\.venv\Scripts\aios-track2.exe llm-smoke
```

Offline known-stub optimization:

```powershell
.\.venv\Scripts\aios-track2.exe optimize --scenario configs\phase1.known_stub.json
```

Synthetic demo:

```powershell
.\.venv\Scripts\aios-track2.exe demo
```

Local API/UI:

```powershell
.\.venv\Scripts\aios-track2.exe serve --host 127.0.0.1 --port 8000
```

После запуска UI доступен по адресу `http://127.0.0.1:8000/`. Основные API:
`GET /api/status`, `/api/scenarios`, `/api/providers`, `/api/llm/models`,
`POST /api/runs`, `GET /api/runs`, `GET /api/runs/{run_id}`,
`GET /api/runs/{run_id}/trace` и `GET /api/runs/{run_id}/schedule`.

Тесты и статические проверки:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m compileall -q src tests experiments
.\.venv\Scripts\python.exe -m pip check
```

## Providers и environment

`known_stub` и `synthetic_mock` — development providers. Они нужны для
детерминированных integration tests и не являются Model Z physics.
`team_surrogate` — подготовленный integration slot; реальная модель пока не
подключена. Provider `surrogate` остаётся unavailable без teammate artifact.
`model_z` fail-closed до verified unchanged high-fidelity execution.

Локальные Polza settings задаются в игнорируемом `.env`; безопасный шаблон
находится в [`.env.example`](.env.example):

```dotenv
POLZA_API_KEY=
POLZA_BASE_URL=https://polza.ai/api/v1
POLZA_MODEL=deepseek/deepseek-v4-flash-0731
POLZA_PROVIDER=fireworks
POLZA_ROUTING_MODE=auto
POLZA_ALLOW_FALLBACKS=true
```

Process environment имеет приоритет над `.env`. Production/demo policy —
availability-oriented `auto` routing с fallback и сохранением actual provider
provenance. Strict provider pinning с `routing_mode=strict` и
`POLZA_ALLOW_FALLBACKS=false` предназначена для benchmark/debug policy и
fail-closed при подтверждённом route mismatch. Значение `POLZA_API_KEY` не
попадает в reports, traces, frontend, logs или exception messages.

## Outputs и claims

Каждый run сохраняется в `outputs/runs/<run_id>/` и содержит stable
`RunResult`/`OptimizationRunReport`, manifest, top candidate summaries,
baseline/optimized/delta NPV/CHDD, provider provenance, repairs, agent traces,
optimizer diagnostics, generated `wells_schedule.inc` и parser parse-back.

`OfficialChddAdapter` остаётся единственным economic authority. Synthetic/mock
и predicted trajectories могут дать `CHDD` только для переданных им данных:

```text
synthetic/stub CHDD != Model Z verified NPV
```

## Ограничения

- Реальный team surrogate ещё не интегрирован.
- High-fidelity unchanged Model Z execution не подтверждён.
- Final submission NPV ещё не получен.
- MAS `SearchPlan` может чрезмерно сузить candidate space, например выбрать
  `producer_regional_scale` при пустых `producer_regional_factors`.
- При `auto` фактический Polza backend может отличаться от configured
  preference; actual route записывается в provenance.
- Development provider results не являются submission claims.
- Часть organizer validation limits остаётся `unknown/unconfigured`.

## Структура репозитория

```text
src/aios_track2/       единственный редактируемый Python source tree
tests/                  тесты проекта
configs/               scenario-конфигурации
experiments/           воспроизводимые development experiments
docs/                  канонические docs, ADR и release status
docs/internal/         исторические research/review, non-canonical
external/organizer/    сохранённые organizer originals
```

`build/`, `dist/`, `*.egg-info/`, `.venv/`, caches и `outputs/` — generated
files. Они игнорируются Git и не должны редактироваться или коммититься.

## Organizer materials

`docs/organizer/` и `external/organizer/` содержат материалы организаторов.
Они сохранены как reference/originals и не изменялись. Их публикация зависит
от прав команды и должна быть отдельно проверена перед public release.

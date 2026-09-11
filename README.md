# AIOS Track 2 — Multi-Agent Reservoir Optimization

Многоагентная система для поиска управляющих воздействий на скважины с
trajectory surrogate и официальным расчётом чистого дисконтированного дохода
(ЧДД, <code>CHDD</code>).

На вход система получает baseline schedule, initial state, горизонт и профиль
ограничений. <code>MAS</code> формирует ограниченный план поиска, numerical optimizer
создаёт конкретные controls, trajectory provider прогнозирует физическую
траекторию, а <code>OfficialChddAdapter</code> считает экономику. На выходе создаются
<code>RunResult</code>, диагностический отчёт и <code>wells_schedule.inc</code>.

> **Статус:** production-hardening candidate. `R1-W6-RATE195` воспроизведён
> Strict OPM дважды, но является только
> `PRE_FINAL_CONSTRAINTS_PHYSICAL_REFERENCE`: в нём отсутствует обязательный
> ремонт скважины 6. Поэтому final submission download закрыт до появления
> нового physical-verified кандидата под финальным профилем.

> `CODE_FREEZE_READY=true` and `SUBMISSION_READY=false` are intentionally
> independent. A run schedule marked `PHYSICAL_VALIDATION_REQUIRED` is a
> non-final Strict OPM input with SHA/provenance; only
> `/api/final-submission/schedule` is the fail-closed final submission download.

## FINAL Track 2 constraints

Единый runtime profile `aios-2026-track2-final-v1` задаёт период управления
AIOS `2007-01-01` → `2025-09-01` exclusive (224 месячных точки), суммарную
закачку воды `<=600 m3/day`, суммарную добычу жидкости `<=600 m3/day`,
предпочтительный trailing 3-month коэффициент компенсации `0.85..1.15`,
среднее пластовое давление `>=108 atm`, BHP добывающих `>=50 atm`, BHP
нагнетательных `<=300 atm` и 16 обязательных `[start,end)` repair windows.

History до `2006-12-31` разрешена только для initialization/context. Она не
попадает ни в выдаваемый `.inc`, ни в submitted CHDD. Compensation — warning и
ranking preference, а не выдуманный hard threshold. Если provider не выдаёт
reservoir pressure, результат явно получает
`UNVALIDATED_AT_SURROGATE_FIDELITY` и не может стать submission-approved.

Predicted run, historical physical reference, current-profile physical
verification и final submission — разные состояния и разные download
границы. Единственный authoritative submission state находится в
`experiments/final_submission/submission_manifest.json`; exact schedule bytes,
candidate id и CHDD связаны SHA-256 binding.

### Evaluator-facing interpretation

- UI demonstrates the AIOS decision-making pipeline; it is not evidence of a
  physical reservoir replay.
- Surrogate outputs are predicted screening results, not physical truth.
- A non-final `wells_schedule.inc` may be exported with candidate SHA-256 and
  provenance for Strict OPM validation.
- Strict OPM is the separate high-fidelity physical-validation lane.
- The FINAL submission download remains fail-closed until physical validation
  and submission approval.
- Final CHDD must be bound to the exact submitted schedule SHA-256.
- Track 2 submitted schedule and CHDD cover only `2007-01-01` through
  `2025-09-01` exclusive; historical controls and economics are excluded.

## Быстрый запуск через Docker

Для evaluator достаточно Git и Docker Desktop / Docker Engine с Compose. Из
корня checkout выполните:

~~~powershell
docker compose up --build
~~~

Затем откройте <http://127.0.0.1:8000>. UI и API сразу используют
repository-owned canonical <code>team_surrogate</code>, numerical optimizer,
constraints и Official CHDD; offline/typed MAS доступен без внешнего API.
Можно запустить approved scenario, получить trace и diagnostics, сгенерировать
и скачать <code>wells_schedule.inc</code>. Артефакт уже входит в repository и
image, поэтому отдельная ручная загрузка project-specific файлов не нужна.
Результаты сохраняются в <code>./outputs</code>. Остановка —
<code>Ctrl+C</code> или <code>docker compose down</code>.

## Live MAS через Polza API

MAS из системы не исчезает: без ключа работает offline/typed MAS, а при
подключённом Polza API live LLM-агенты формируют тот же bounded typed
<code>SearchPlan</code>. Optimizer, constraints, surrogate и Official CHDD
остаются тем же численным контуром; LLM не назначает authoritative rates и не
считает CHDD напрямую.

Без <code>.env</code> и без внешнего API продолжают работать UI/API, canonical
surrogate, optimizer, constraints, Official CHDD, offline/typed MAS и генерация
с последующим скачиванием <code>wells_schedule.inc</code>.

Для native/developer запуска на Windows создайте локальный секретный файл:

~~~powershell
Copy-Item .env.example .env
~~~

Затем откройте <code>.env</code> и задайте переменной
<code>POLZA_API_KEY</code> свой секрет. Остальные значения возьмите из
<code>.env.example</code>:

~~~text
POLZA_BASE_URL=https://polza.ai/api/v1
POLZA_MODEL=deepseek/deepseek-v4-flash-0731
POLZA_PROVIDER=fireworks
POLZA_ROUTING_MODE=auto
POLZA_ALLOW_FALLBACKS=true
~~~

<code>.env</code> игнорируется Git и не должен попадать в commit, package или
Docker image. Compose читает этот ignored <code>.env</code> для interpolation и
передаёт optional <code>POLZA_*</code> variables в container runtime. После
заполнения ключа используйте тот же основной запуск:

~~~powershell
docker compose up --build
~~~

При непустом <code>POLZA_API_KEY</code> live Polza provider становится доступен
в UI/API и MAS ON выполняет реальные typed LLM calls. Без ключа тот же Compose
flow остаётся offline/typed: приложение не падает, а live capability показывает
понятное отсутствие конфигурации. Отдельный <code>AIOS_LLM_ENABLED</code> не
требуется и Compose больше не выставляет его принудительно.

## Developer / Native installation

### Evaluator-facing MAS contract

Live LLM agents work when a `POLZA_API_KEY` is configured. Without the key the
system uses offline/typed MAS and keeps the complete numerical optimization
pipeline. Both modes are real typed multi-agent flows:

```text
without POLZA_API_KEY       with POLZA_API_KEY
Production Planner           Production Planner (live Polza)
Injection Planner            Injection Planner (live Polza)
Coordinator                  Coordinator (live Polza)
        -> typed SearchPlan -> optimizer -> constraints -> surrogate -> Official CHDD
```

The result UI exposes the execution status, the three roles, typed proposals,
conflicts and coordinator resolution, compiled `SearchPlan`, and an expandable
raw JSON trace. Rates are generated only by the numerical optimizer; Official
CHDD remains the economic authority. See
[`docs/mas-architecture.md`](docs/mas-architecture.md) and run the bounded
demo with:

```powershell
.\\.venv\\Scripts\\aios-track2.exe optimize --scenario configs/mas_live_demo.json
```

Требуется Git, Python 3.11 или 3.12. Из корня checkout:

~~~powershell
py -3.11 -m venv .venv
.\\.venv\\Scripts\\python.exe -m pip install -e ".[dev,surrogate]"
.\\.venv\\Scripts\\aios-track2.exe status
.\\.venv\\Scripts\\aios-track2.exe artifacts verify
~~~

Для offline smoke артефакт не нужен:

~~~powershell
.\\.venv\\Scripts\\aios-track2.exe optimize --scenario configs/phase1.known_stub.json --optimization-budget 2 --search-width 2
~~~

Canonical artifact поставляется в checkout; отдельная загрузка project-specific
файлов не нужна. Перед canonical optimize проверьте его identity и checkpoint
hash:

~~~powershell
.\\.venv\\Scripts\\aios-track2.exe artifacts verify
.\\.venv\\Scripts\\aios-track2.exe optimize --scenario experiments/campaign/configs/baseline_real_initial_state_v1.json --optimization-budget 2 --search-width 2
~~~

### Native UI

~~~powershell
.\\.venv\\Scripts\\aios-track2.exe serve --host 127.0.0.1 --port 8000
~~~

Откройте <http://127.0.0.1:8000>. Native UI предоставляет approved-сценарии,
MAS ON/OFF, provider, seed, budget, search width/profile, результаты, trace,
diagnostics, history и скачивание <code>wells_schedule.inc</code>.

## Быстрая ориентация

| | Текущее состояние |
|---|---|
| Track | AIOS 2026, Track 2 |
| Цель | constrained well-control search с максимизацией официального CHDD |
| MAS | typed production/injection planners и coordinator; live LLM-агенты работают при подключённом Polza API |
| Surrogate | <code>WellST-v1</code>, artifact <code>wellst-v1-ec95df7f7c95</code>, <code>provisional_pretrain</code> |
| Экономика | immutable organizer CHDD через <code>OfficialChddAdapter</code> |
| UI/API | FastAPI, локальный <code>http://127.0.0.1:8000</code> |
| Python | <code>&gt;=3.11,&lt;3.13</code> |
| Code freeze gate | <code>READY</code>: constraints, repairs, AIOS-only export, fail-closed submission, tracked artifact, fresh-snapshot checks and tests pass; host-side Docker build/runtime/UI/API validation passed |
| External submission gate | <code>OPEN</code>: organizer-native validation и защищённые labels не доступны локально |

## Идея решения

~~~text
MAS -> SearchPlanCompiler -> optimizer -> constraints
    -> TrajectoryProvider -> TrajectoryValidator
    -> OfficialChddAdapter -> best candidate -> wells_schedule.inc
~~~

MAS работает в обоих режимах. Без `POLZA_API_KEY` система использует
offline/typed MAS и сохраняет весь numerical optimization pipeline. При
подключённом Polza API live LLM-агенты формируют тот же typed `SearchPlan`:

~~~text
без POLZA_API_KEY                  с POLZA_API_KEY
-> typed/offline MAS               -> live LLM agents через Polza
-> optimizer                       -> typed SearchPlan
-> constraints                     -> optimizer
-> surrogate                       -> constraints
-> CHDD                            -> surrogate
                                    -> CHDD
~~~

- <code>MAS</code> выбирает направление и bounded scope поиска.
- Optimizer создаёт конкретные численные controls.
- Surrogate предсказывает trajectories для быстрого screening.
- <code>ConstraintEngine</code> проверяет и ремонтирует controls.
- <code>TrajectoryValidator</code> проверяет покрытие, поля, единицы и provenance.
- Official CHDD остаётся единственным экономическим authority.
- LLM не задаёт authoritative rates, не создаёт <code>Candidate</code>, не вызывает CHDD
  напрямую и не генерирует trajectory.

~~~mermaid
flowchart LR
    A[OptimizationScenario] --> B{MAS ON/OFF}
    B --> C[Typed intents]
    C --> D[SearchPlanCompiler]
    D --> E[Sparse hierarchical optimizer]
    E --> F[ConstraintEngine]
    F --> G[TrajectoryProvider]
    G --> H[TrajectoryValidator]
    H --> I[CandidateEvaluator]
    I --> J[OfficialChddAdapter]
    J --> K[RunResult / top candidates]
    K --> L[wells_schedule.inc]
    M[PhysicalVerificationService] -. separate lane .-> N[Strict OPM]
    N --> J
~~~

## Результаты и evidence

### Current physical evidence: R1-W6-RATE195

Это отдельная локальная Strict OPM lane для текущего manifest-approved
incumbent. Она не является predicted surrogate screening и не подтверждает
organizer-native parity.

| Показатель | Значение |
|---|---:|
| Baseline Official CHDD | <code>11773.948156824054 M RUB</code> |
| Current incumbent R1-W6-RATE195 | <code>11919.928708790138 M RUB</code> |
| Delta | <code>+145.98055196608402 M RUB</code> |
| Uplift | <code>+1.2398606654427577%</code> |
| Reproductions | <code>2</code> |
| Absolute difference | <code>0.0</code> |
| Verification | <code>PROVISIONAL_STRICT_OPM</code> |
| Organizer-native uplift | <code>NOT CONFIRMED</code> |

R1-W6-RATE195 меняет control injector well <code>6</code> на <code>RATE 195</code> в окне
<code>2007-01-01</code> — <code>2025-08-01</code>. С schedule hash и control audit можно
ознакомиться в [<code>docs/physical-verification.md</code>](docs/physical-verification.md)
и [текущем реестре](experiments/physical_optimization_campaign/physical_incumbent.json).

Исторический H14-001 (well 6, RATE 200, <code>11918.286708230084 M RUB</code>)
сохранён как отдельное evidence и не является текущим incumbent. Подробности:
[<code>docs/h14-evidence.md</code>](docs/h14-evidence.md).

### Canonical predicted screening

Для artifact <code>wellst-v1-ec95df7f7c95</code> и canonical scenario зафиксированы
две search policies. Frozen narrow benchmark:

~~~text
baseline Predicted CHDD = 5185.243088568884 M RUB
best     Predicted CHDD = 5233.225587624789 M RUB
delta    Predicted CHDD = 47.982499055905464 M RUB
~~~

Для recommended expanded preset <code>recommended_wide_16</code> (budget 256,
width 16, max selected wells 2) strongest predicted result:

~~~text
baseline Predicted CHDD = 5185.243088568884 M RUB
best     Predicted CHDD = 5235.051104321841 M RUB
delta    Predicted CHDD = 49.808015752957544 M RUB
uplift   Predicted CHDD = 0.9605724341595807%
winner   well 76
~~~

Wide-16 is a tested expanded preset, not a pure width-only ablation: it also
widens the selected-well cap. Neither result is a physical replay or submission
NPV. MAS is functional and traceable, but controlled evidence does not confirm
an objective benefit over MAS OFF. Do not compare predicted uplift with the
current physical incumbent as one metric; see
[evaluator briefing](docs/evaluator-briefing.md).

## Артефакты и выход

Canonical artifact поставляется вместе с repository и находится в:

~~~text
artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/
~~~

Проверка:

~~~powershell
.\\.venv\\Scripts\\aios-track2.exe artifacts status
.\\.venv\\Scripts\\aios-track2.exe artifacts verify
~~~

В стандартном запуске путь берётся относительно repository root. Для advanced
deployment поддерживается явный override <code>AIOS_TEAM_SURROGATE_ARTIFACT</code>;
обычный clone в нём не нуждается.

Каждый run создаёт отдельную директорию под <code>outputs/runs/&lt;run_id&gt;/</code> с
<code>run_report.json</code>, <code>manifest.json</code>, <code>wells_schedule.inc</code> и связанными
diagnostics. UI/API никогда не возвращают секретный <code>POLZA_API_KEY</code>.

## Проверки

~~~powershell
.\\.venv\\Scripts\\python.exe -m pytest -q
.\\.venv\\Scripts\\python.exe -m compileall -q src tests experiments
.\\.venv\\Scripts\\python.exe -m pip check
git diff --check
~~~

## Документация

Текущая документация начинается с [<code>docs/README.md</code>](docs/README.md). Быстрые
ссылки:

- [Установка и первый запуск](docs/getting-started.md)
- [Архитектура и authority boundaries](docs/architecture.md)
- [Пользовательский UI guide](docs/user-guide.md)
- [Operator guide](docs/operator-guide.md)
- [Physical verification и H14](docs/physical-verification.md)
- [H14-001 evidence page](docs/h14-evidence.md)
- [CHDD, NPV и экономика](docs/economics-and-chdd.md)
- [Evaluator briefing и tracker handoff](docs/evaluator-briefing.md)
- [Artifacts](docs/artifacts.md)
- [Reproducibility](docs/reproducibility.md)
- [API](docs/api.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Requirements matrix](docs/requirements-compliance.md)
- [Limitations и claims policy](docs/limitations.md)
- [Release readiness](docs/release-readiness.md)
- [Карта всей документации](docs/documentation-map.md)

История Phase 1–19 сохранена в <code>experiments/</code> и внутренних review/research
материалах. Она нужна для provenance и evidence, но не является инструкцией
по текущему запуску.

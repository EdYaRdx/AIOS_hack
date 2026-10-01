# Пользовательский guide

> **UI snapshot notice.** This guide describes the earlier application registry and screen copy. For final defense, verify the exact build and follow [the current demo script](defense/05_DEMO_SCRIPT.md); do not treat R1 labels as the CANDIDATE_SAFE final identity.

## Перед запуском

Откройте UI и сначала проверьте верхний статус. Важные состояния:

- Official CHDD — реализован и используется для baseline и candidates.
- <code>team_surrogate</code> — доступен только если установлен внешний artifact и есть
  optional PyTorch runtime.
- <code>model_z</code> — fail-closed, пока unchanged high-fidelity path не подтверждён.
- live LLM — environment-sensitive; отсутствие ключа не мешает MAS OFF.

Красный или provisional статус не означает сбой UI. Он означает границу
доказательства и должен оставаться видимым.

## Выбор сценария

UI показывает только approved catalog:

| Label | Scenario | Горизонт | Provider |
|---|---|---:|---|
| Smoke | <code>phase1-known-stub</code> | 1 месяц | <code>known_stub</code> |
| Quick Demo | <code>kt2-surrogate-demo</code> | 4 месяца | <code>team_surrogate</code> |
| Canonical | <code>baseline-real-initial-state-v1</code> | 224 месяца, 103 wells | <code>team_surrogate</code> |

Canonical path — <code>experiments/campaign/configs/baseline_real_initial_state_v1.json</code>.
Его relative references на baseline Model Z schedule, initial-state CSV/metadata и
artifact должны остаться на месте.

## Запуск эксперимента

1. Выберите scenario.
2. Выберите trajectory provider, доступный в текущем окружении.
3. Выберите MAS OFF для полностью offline deterministic run или MAS ON для live
   planning через Polza.
4. Укажите seed и evaluation budget.
5. Для canonical задайте search width отдельно от budget. Frozen narrow
   reproduction использует width <code>2</code>, evidence-based wide search — width <code>16</code>.
6. Выберите search profile.
7. Нажмите Run experiment.

MAS не передаёт optimizer готовые rates. Даже при MAS ON numeric controls
генерируются и проверяются теми же runtime boundaries.

## Как читать результат

### Economic cards

- **Baseline CHDD** — Official CHDD для исходного baseline schedule.
- **Optimized/Best CHDD** — Official CHDD для выбранного feasible candidate.
- **Delta** — разница best minus baseline.
- **Uplift** — delta относительно baseline.
- **Runtime** — время текущего run.

Для surrogate-backed run это predicted CHDD: Official CHDD применён к
predicted trajectory. Это не strict OPM output.

### Verification badges

| UI label | Смысл |
|---|---|
| Trajectory Validated | trajectory прошла structural/semantic validator |
| Search Feasible | candidate controls прошли search constraints |
| Validation Ready | готовность к следующему validation lane, не доказательство physics |
| Surrogate Loaded | artifact загружен и contract проверен |
| High Fidelity Verified | только true при подтверждённой high-fidelity evidence |

<code>High Fidelity Verified = NO</code> для текущего surrogate result — ожидаемое состояние.

### Provenance и explanations

Панель результата показывает scenario, horizon, initial state, wells,
trajectory provider, artifact identity, economic authority и value status.
Diagnostics объясняют:

- requested/effective evaluation budget;
- search width и selected wells;
- raw, unique и admitted candidates;
- baseline/challenger evaluations;
- surrogate и Official CHDD calls;
- beam width, iterations и budget exhaustion.

MAS trace показывает planner/coordinator events, tool calls и effective
SearchPlan. Это audit trace, а не chain-of-thought.

### Changed wells и top candidates

Changed wells показывают даты и effective controls победившего candidate.
Top candidates позволяют сравнить несколько screened candidates, а не только
winner. Если delta равна нулю, смотрите diagnostics: alternatives могли быть
отсечены budget/search width, оказаться infeasible или быть хуже baseline.

### Physical evidence panel

Текущий `R1-W6-RATE195` отображается отдельной physical evidence-панелью. Его
physical result нельзя смешивать с predicted карточками текущего run. H14-001
остаётся историческим reference. Подробная интерпретация:
[H14 evidence](h14-evidence.md).

### Download

Ссылка Download wells schedule скачивает artifact текущего run:
<code>wells_schedule.inc</code>. Рядом сохраняются report, manifest, trace и diagnostics
в <code>outputs/runs/&lt;run_id&gt;/</code>.

## MAS ON без ключа

MAS ON требует configured <code>POLZA_API_KEY</code>. Без него UI возвращает typed
<code>LLM_CONFIGURATION_ERROR</code>. Это fail-closed поведение. Для offline демонстрации
переключите MAS OFF и выберите <code>known_stub</code> или <code>synthetic_mock</code>.

## API как альтернативный UI

То же действие доступно через <code>POST /api/runs</code>; схема и error codes описаны в
[api.md](api.md). Browser не может передать произвольный host path: scenario
берётся из approved catalog, numeric overrides bounded валидируются сервером.

# Independent UI / Product / Runtime Review

> **Dated review snapshot (2026-09-08).** Findings below describe the UI state inspected on that date. A later local review is preserved but not published on origin/ui; use [the final defense demo notes](defense/05_DEMO_SCRIPT.md) and verify the actual build before presentation.

Дата проверки: 2026-09-08

Объект: текущая оболочка AIOS Track 2, FastAPI API и локальный evaluator-facing workflow.

Режим: read-only review. Runtime, UI, Dockerfile и тестовая логика в рамках этой проверки не изменялись.

## Вердикт

`UI_REVIEW_PASS = false`
`PRODUCTION_UI_READY = false`

Интерфейс уже представляет цельный evaluator workflow: есть Overview, запуск, результат, History, physical evidence, setup и technical view; API возвращает утверждённый каталог, provider availability, run report, trace и `wells_schedule.inc`. Claim boundaries в целом сформулированы честно.

До production-ready остаются два функциональных UX-рискa: недоступный provider может оказаться выбранным как текущий после загрузки inspector, а длительный запуск не имеет устойчивого состояния выполнения и polling после перезагрузки. Кроме того, release-проверка браузером, responsive layout и Docker image не была завершена из-за недоступных внешних инструментов. Это не позволяет объявить визуальный и operational pass.

## Что проверено

- `GET /api/status` возвращает `COMPLETE_WITH_EXTERNAL_BLOCKERS`, `experiment_api_ready=true`, `experiment_ui_ready=true`, `team_surrogate_provider_ready=true`, `high_fidelity_model_z_verified=false` и `current_replay_executable=false`.
- `GET /api/scenarios` возвращает Smoke, Quick Demo и canonical с точным путём `experiments/campaign/configs/baseline_real_initial_state_v1.json`.
- Canonical inspector подтверждает 103 скважины, 224 месяца, начальное состояние `2007-01-01`, artifact `wellst-v1-ec95df7f7c95`, `PREDICTED`-статус и отдельную физическую ссылку `11773.948156824054`.
- `GET /api/providers` показывает product-facing provider labels в UI, availability и fail-closed catalog.
- Offline `known_stub` run через `POST /api/runs` создаёт отдельный run ID, report, trace endpoint, history row и `wells_schedule.inc`.
- Два последовательных run с разными seed получили разные run IDs и отдельные результаты; старый report не перезаписывается.
- Invalid run ID и invalid schedule download возвращают typed `RUN_NOT_FOUND`.
- HTML не содержит `POLZA_API_KEY`; в API status ключ представлен только как configured/not configured.
- JavaScript извлечён из HTML и прошёл `node --check`.

## Findings

### HIGH

#### UI-001 — Недоступный provider может быть выбран как текущий

- **CATEGORY:** provider UX / fail-closed interaction
- **SCREEN:** Optimize / Run configuration
- **OBSERVED:** `renderProviders()` правильно добавляет `disabled` для unavailable provider, но `renderInspector()` ищет provider через `!x.disabled`. В объекте API есть `available`, а поля `disabled` нет. Поэтому canonical scenario с отсутствующим artifact может программно выбрать disabled `team_surrogate`.
- **EXPECTED:** если provider сценария недоступен, форма должна явно показать blocked state и выбрать первый доступный provider либо потребовать явного выбора; disabled option не должен выглядеть текущим runnable selection.
- **ROOT_CAUSE:** `src/aios_track2/api/ui.py:131-132` проверяет DOM-смысл `disabled` на API metadata вместо `x.available === true`.
- **REPRODUCTION:** запустить UI без `artifacts/team_surrogate/...`; загрузить canonical inspector; provider catalog пометит Team surrogate unavailable, но inspector всё равно выставит его в select; submit завершится только после HTTP `PROVIDER_UNAVAILABLE`.
- **RECOMMENDED_FIX:** разделить `scenario provider` и `selected runnable provider`; проверять `available`, добавить заметный preflight reason и не разрешать запуск disabled option.
- **REGRESSION_RISK:** высокий риск провала первого evaluator run и ложного впечатления, что artifact установлен.

#### UI-002 — Нет устойчивого состояния выполняющегося запуска

- **CATEGORY:** run UX / runtime observability
- **SCREEN:** Optimize → Runs
- **OBSERVED:** browser хранит `state.pending` только в памяти вкладки, отправляет один долгий `POST /api/runs`, скрывает предыдущий result и ждёт ответ. API не выдаёт `in_progress` run ID, progress endpoint или durable execution state.
- **EXPECTED:** после старта должен существовать отдельный run state с параметрами, queued/running/completed/failed статусом, polling/reload recovery и явным запретом смешивать старый result с текущим.
- **ROOT_CAUSE:** `src/aios_track2/api/ui.py:139` и синхронный `ExperimentService.run()` в `src/aios_track2/api/server.py:550-621`; history добавляется только после завершения.
- **REPRODUCTION:** начать canonical/team surrogate run, обновить страницу или открыть UI во второй вкладке во время вычисления. Текущая вкладка теряет `pending`, а API не предоставляет способ отличить running run от отсутствующего результата.
- **RECOMMENDED_FIX:** ввести durable run state и `GET /api/runs/{id}/status` либо SSE/polling; сохранять request provenance до запуска optimizer.
- **REGRESSION_RISK:** высокий риск stale/blank screen, повторного запуска и слабой объяснимости долгих вычислений.

#### UI-003 — Визуальный, responsive и accessibility pass не подтверждён автоматикой

- **CATEGORY:** verification / release gate
- **SCREEN:** все views, 1280/1440/1920 и mobile widths
- **OBSERVED:** существующие UI tests в основном проверяют HTML markers, API catalog/status и offline API run; browser automation, screenshots, tab-order, real focus behavior и screen-reader semantics в доступном наборе не покрыты.
- **EXPECTED:** хотя бы smoke через реальный браузер на desktop/mobile с проверкой overflow, focus, disabled state, empty/error/loading states и переходов между views.
- **ROOT_CAUSE:** `tests/test_phase15_ui.py` и `tests/test_phase19_operational.py` не являются browser-level tests; в текущем окружении browser connector недоступен.
- **REPRODUCTION:** попытка открыть UI через CUA завершилась `No browser is available`; Docker daemon также недоступен для image smoke.
- **RECOMMENDED_FIX:** добавить Playwright/browser smoke в release pipeline или выполнить эквивалентный ручной checklist перед release seal.
- **REGRESSION_RISK:** высокий: CSS может выглядеть приемлемо в исходном screenshot и ломаться на другом viewport или при реальном API error.

### MEDIUM

#### UI-004 — Docker image и host runtime требуют разных artifact delivery paths

- **CATEGORY:** deployment / provider availability
- **SCREEN:** Setup, Optimize, Docker deployment
- **OBSERVED:** `.dockerignore:25` исключает `artifacts/`, Dockerfile не копирует checkpoint weights. Чистый image не может показать team surrogate как available без внешнего read-only mount.
- **EXPECTED:** это должно быть абсолютно очевидно в стартовом preflight: либо artifact установлен через documented mount, либо canonical provider заблокирован до выбора.
- **ROOT_CAUSE:** artifact намеренно доставляется вне Git/package; текущая UI availability зависит от окружения запуска.
- **REPRODUCTION:** `docker run` без `-v <repo>/artifacts:/app/artifacts:ro` на image, содержащем только source/config, не имеет team artifact. В этой проверке Docker daemon не ответил, поэтому image behavior не был повторно измерен.
- **RECOMMENDED_FIX:** сохранить external-artifact policy, но сделать Docker preflight и startup message явными; не показывать host-like readiness claim без artifact mount.
- **REGRESSION_RISK:** средний: evaluator может открыть UI и получить другую матрицу providers, чем разработчик на host.

#### UI-005 — Run report отдаёт абсолютные локальные пути

- **CATEGORY:** API contract / portability
- **SCREEN:** Results → Technical details / raw JSON
- **OBSERVED:** report содержит `schedule_path`, `report_path`, `manifest_path` и `artifact` с абсолютными путями, сформированными из `output_root`.
- **EXPECTED:** public report должен содержать run-relative artifact names/URLs или относительные paths; host filesystem path не должен быть частью переносимого evaluator contract.
- **ROOT_CAUSE:** `src/aios_track2/runtime/optimize.py:413` и `src/aios_track2/runtime/report.py:181-184` сериализуют `Path` после `.resolve()` без public/private projection.
- **REPRODUCTION:** offline API run в temp output root; ответ `POST /api/runs` содержит абсолютные `schedule_path`/`report_path`/`manifest_path`.
- **RECOMMENDED_FIX:** отделить internal filesystem paths от public RunResult; наружу отдавать `run_id`, relative artifact names и download URLs.
- **REGRESSION_RISK:** средний: reports плохо переносятся между host, Docker и package extraction и раскрывают структуру окружения.

#### UI-006 — Метрика changed wells неверна для non-canonical runs

- **CATEGORY:** result semantics / copy
- **SCREEN:** Runs → Result
- **OBSERVED:** статическая подпись под `changed-well-count` говорит `Из 103 / фактический run report`, хотя Smoke содержит 1 well, а Quick Demo и другие scenarios могут иметь другую cardinality.
- **EXPECTED:** denominator должен быть взят из scenario inspector текущего run или подпись должна быть нейтральной.
- **ROOT_CAUSE:** hardcoded copy в `src/aios_track2/api/ui.py:79`.
- **REPRODUCTION:** выполнить `phase1-known-stub`; result показывает changed-well count относительно 103.
- **RECOMMENDED_FIX:** передавать `well_count` в report/result view и вычислять подпись по текущему scenario.
- **REGRESSION_RISK:** средний: evaluator может принять development smoke за canonical 103-well run.

#### UI-007 — History является неограниченным JSONL и полностью перечитывается

- **CATEGORY:** operational robustness
- **SCREEN:** Runs → History / API `GET /api/runs`
- **OBSERVED:** каждый завершённый run добавляется в `run_history.jsonl`, а `history()` читает весь файл и строит полный dictionary в памяти; retention, pagination и size limit отсутствуют.
- **EXPECTED:** история должна иметь bounded retention/pagination либо явную policy для long-running campaigns.
- **ROOT_CAUSE:** `src/aios_track2/api/server.py:644-690`.
- **REPRODUCTION:** накопить длительную серию runs; каждый reload `/api/runs` линейно перечитывает и сортирует весь журнал.
- **RECOMMENDED_FIX:** добавить pagination/retention/indexed store или ограниченный operational history с отдельным archive.
- **REGRESSION_RISK:** средний: UI latency и память ухудшаются по мере автономной кампании.

### LOW

#### UI-008 — Deep link открывает view, но не конкретный run

- **CATEGORY:** navigation / evaluator workflow
- **SCREEN:** History / Results
- **OBSERVED:** hash содержит только view (`#runs`), а selected report хранится в JS state; ссылка из history после клика работает, но URL нельзя передать так, чтобы сразу открыть конкретный `run_id`.
- **EXPECTED:** `#runs/<safe-run-id>` или query parameter должен восстанавливать выбранный immutable report.
- **ROOT_CAUSE:** `nav()` и `loadHistory()` в `src/aios_track2/api/ui.py:122,138` не кодируют run ID в URL.
- **REPRODUCTION:** открыть run из history, скопировать URL и загрузить его в новой вкладке; новая вкладка показывает history без выбранного result.
- **RECOMMENDED_FIX:** добавить safe deep-link и 404 state для неизвестного run ID.
- **REGRESSION_RISK:** низкий/средний: слабее handoff и judge review по ссылке.

#### UI-009 — Active navigation state не объявлен как `aria-current`

- **CATEGORY:** accessibility
- **SCREEN:** sidebar navigation
- **OBSERVED:** активность задаётся CSS class `active`; визуальный focus style есть, но семантический active state для assistive technology не обновляется.
- **EXPECTED:** активный view должен иметь `aria-current="page"` или эквивалентную семантику; loading/error states должны быть проверены реальным screen reader smoke.
- **ROOT_CAUSE:** `nav()` в `src/aios_track2/api/ui.py:122` переключает class без ARIA state.
- **RECOMMENDED_FIX:** синхронизировать `aria-current` с hash navigation и провести keyboard audit.
- **REGRESSION_RISK:** низкий: основная клавиатурная навигация не должна измениться.

#### UI-010 — Старый HTML shell остаётся unreachable dead code

- **CATEGORY:** maintainability / release hygiene
- **SCREEN:** server-rendered entry point
- **OBSERVED:** `_html()` немедленно возвращает `render_ui(...)`, после чего в `server.py` остаётся большой legacy return с прежней разметкой.
- **EXPECTED:** единственный active shell должен иметь один source of truth; legacy вариант должен быть удалён или явно вынесен в historical fixture.
- **ROOT_CAUSE:** `src/aios_track2/api/server.py:191-199`.
- **RECOMMENDED_FIX:** после отдельного approval удалить unreachable markup и оставить ссылку на review/историю, не меняя active UI behavior.
- **REGRESSION_RISK:** низкий функционально, но средний риск расхождения текстов и duplicate IDs при будущих правках.

## Что не является проблемой

- MAS OFF явно подписывается как режим без agent trace; UI не приписывает ему работу трёх агентов.
- Для MAS ON result использует фактический `agent_trace` и число уникальных agent names, а не статическое обещание.
- `PREDICTED_SURROGATE`, `PROVISIONAL_STRICT_OPM` и `ORGANIZER_REFERENCE` визуально разделены; H14 numbers берутся из status evidence и не подменяют predicted run values.
- Scenario IDs принимаются только из explicit catalog; outside paths через API отвергаются.
- Artifact identity и checkpoint hash проходят fail-closed catalog check; silent fallback на другой checkpoint не наблюдался.
- API не отдаёт `POLZA_API_KEY` и не встраивает его в HTML.

## Оценки

| Область | Оценка / 10 | Комментарий |
|---|---:|---|
| IA и структура | 8 | Views и evaluator path понятны, но часть technical tools всё ещё ведёт в общий Runs view. |
| Визуальный дизайн | 8* | Цельная система цветов, карточек и сеток; `*` live screenshot/responsive pass не подтверждён. |
| Простота для нового пользователя | 7 | Smoke/canonical path есть, но unavailable default provider снижает первый-run clarity. |
| Evaluator clarity | 8 | Evidence lanes и claim boundaries хорошо разделены. |
| Run UX | 6 | Нет durable in-progress state, polling и reload recovery. |
| MAS UX | 6 | OFF честен, ON trace виден после run; до запуска нет ясного preflight/availability narrative. |
| Evidence clarity | 8 | H14 и predicted surrogate не смешиваются. |
| Artifact UX | 7 | Artifact checks и product labels есть, но host/container availability различается. |
| Technical UX | 7 | Raw diagnostics доступны, но absolute paths и общий technical destination ухудшают handoff. |
| Accessibility | 6* | Labels/focus/status предусмотрены; реальная keyboard/screen-reader проверка отсутствует. |
| Robustness | 5 | Error states и safe IDs есть, но нет progress/deep-link/history retention. |
| Production readiness | 5 | Сильный offline evaluator prototype, но не закрыты HIGH findings и external verification. |

## TOP_10_FIXES

1. Исправить provider preselection на проверку `available` и явный blocked state.
2. Добавить durable `queued/running/completed/failed` run state и polling/reload recovery.
3. Выполнить browser smoke с реальными desktop/mobile viewports, focus и error states.
4. Зафиксировать Docker artifact mount preflight и одинаковые readiness claims в host/container.
5. Убрать absolute filesystem paths из public RunResult, оставив relative names/URLs.
6. Убрать hardcoded `103` из changed-well result card.
7. Ограничить/paginate run history для autonomous campaign.
8. Добавить deep link на конкретный immutable run report.
9. Синхронизировать `aria-current` и завершить keyboard/screen-reader audit.
10. Удалить unreachable legacy HTML после отдельной regression-проверки.

## Ограничения проверки

- Browser connector в текущем окружении отсутствовал (`No browser is available`), поэтому screenshots, реальные click flows, tab order и responsive pixel behavior помечены как unverified.
- Docker daemon не ответил на `docker info` с ошибкой API route для `dockerDesktopLinuxEngine`; image build/fresh-container smoke не выполнялся.
- Live Polza/MAS ON не запускался в рамках этой read-only UI review; проверен offline API path.
- Никакие runtime/UI/config/test files не менялись; добавлены только этот отчёт и machine-readable JSON.
- Current corrective-pass evidence supersedes the earlier read-only snapshot below; the original observations remain retained for audit history.

## Corrective-pass disposition (2026-09-08)

The following decisions close the actionable findings from the independent review.

| Finding | Decision | Evidence / remaining boundary |
|---|---|---|
| UI-001 unavailable provider selection | `FIX` | UI now uses `available === true`, shows provider preflight state, and refuses an unavailable run. Covered by `tests/test_ui_corrective.py`. |
| UI-002 durable run lifecycle | `FIX` | `requested_run_id`, durable `run_status.json`, `GET /api/runs/{run_id}/status`, UI polling, duplicate-run disabling, and failure recovery are implemented and tested. |
| UI-003 visual/responsive/browser acceptance | `DEFER` | Static HTML/JS, accessibility attributes, and responsive CSS are covered; browser connector was unavailable, so screenshots and real viewport/focus acceptance remain unverified. |
| UI-004 external artifact delivery | `ACCEPT` | The external read-only artifact mount is an intentional delivery contract. Provider availability is now fail-closed in UI/API; fresh Docker validation remains blocked by the local Docker daemon. |
| UI-005 absolute paths in public reports | `FIX` | API run/get/trace responses now expose download URLs and remove local filesystem paths. Internal CLI/report files retain their existing authority contract. |
| UI-006 hard-coded 103-well copy | `FIX` | Result copy is updated from the actual run scenario inspector well count; canonical remains 103 while smoke runs are not mislabeled. |
| UI-007 unbounded history response | `FIX` | `GET /api/runs?limit=...` is bounded to 1..500 and the UI consumes the bounded surface. Long-term retention remains an operational policy. |
| UI-008 run deep links | `DEFER` | History still opens an immutable report by run ID through the existing API flow; a reload-safe hash deep-link is a low-priority navigation enhancement. |
| UI-009 `aria-current` | `FIX` | Active navigation synchronizes `aria-current="page"`; real screen-reader acceptance remains part of the deferred browser pass. |
| UI-010 unreachable legacy shell | `ACCEPT` | The active shell is `api.ui.render_ui`; legacy markup is retained as historical reference to avoid unrelated deletion during release hardening. |

No numerical core, surrogate weights, Official CHDD implementation, optimizer
semantics, organizer originals, or BLIND materials were changed by this pass.

Current corrective-pass test result: `214 passed`. External verification gates
remain explicit: Docker image/fresh-container acceptance and browser screenshots
were not claimable in the local environment.

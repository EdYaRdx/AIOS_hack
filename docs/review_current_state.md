# Рецензия текущего состояния AIOS

Дата: 2026-08-29. Рецензия выполнена по реальному коду в
src/aios_track2, тестам и CLI. Статусы означают:

IMPLEMENTED — код вызывается и имеет проверку; PARTIALLY_IMPLEMENTED —
работает только в ограниченном scope; SCAFFOLD_ONLY — boundary/trace без
полной функции; CONFIGURED_BUT_UNUSED — настройка есть, но не используется
в текущем основном пути; NOT_IMPLEMENTED — кода нет; BLOCKED — нужен
внешний artifact или authority; DEPRECATED — не следует использовать.

## 1. Общая оценка

Репозиторий представляет собой воспроизводимый integration skeleton для
constrained numerical optimization. Его сильные стороны — порядок
constraint -> provider -> official CHDD, provenance, deterministic offline
runs, scenario boundary и честный fail-closed Model Z path.

Это ещё не production optimizer Model Z и не готовая MAS. Synthetic/mock
результаты доказывают wiring, а не reservoir physics. Основные ограничения
внешние: verified simulator, labels, teammate surrogate и organizer
validation contract отсутствуют.

## 2. Что действительно реализовано

| Компонент | Статус | Факт по коду |
|---|---|---|
| Model Z parser | IMPLEMENTED | Supported subset и effective last command |
| Model Z writer | IMPLEMENTED | Conservative include output |
| Command event audit | IMPLEMENTED | Ordered events и same-date overwrite marker |
| Domain model | IMPLEMENTED | Typed dataclasses и invariants |
| OptimizationScenario | IMPLEMENTED | JSON runtime input |
| SearchPlan | IMPLEMENTED | Scope, horizon, events, budget, priors |
| SearchPlanCompiler | IMPLEMENTED | Проверка wells/regions/time/capability |
| ScenarioBrief | IMPLEMENTED | Typed analytics summary |
| Analytics | IMPLEMENTED | Field/region/well/provider/constraint summaries |
| Intents | IMPLEMENTED | Bounded production/injection semantic scope |
| AiosAgentTools | IMPLEMENTED | Transport-neutral typed facade |
| ConstraintEngine | IMPLEMENTED | Reject, repair, warning, unknown |
| CandidateEvaluator | IMPLEMENTED | Единственная evaluation boundary |
| TrajectoryProvider contract | IMPLEMENTED | Required fields, provenance, typed failures |
| KnownStubTrajectoryProvider | IMPLEMENTED | Exact predefined lookup, invocation count |
| Synthetic provider | IMPLEMENTED | Deterministic mock without reservoir physics |
| Official CHDD | IMPLEMENTED | Adapter delegates to organizer Python |
| Cache, dedup, budgets | IMPLEMENTED | Diagnostics и stable fingerprints |
| Artifacts / RunResult | IMPLEMENTED | Report, manifest, schedule, parse-back |
| Experiment history | IMPLEMENTED | EXP-001 и blocked entries recorded |

## 3. Что реализовано частично

| Компонент | Статус | Ограничение |
|---|---|---|
| Surrogate provider | PARTIALLY_IMPLEMENTED | Ridge/graph baseline существует, Model Z model/checkpoint отсутствуют |
| Model Z truth provider | BLOCKED | Намеренно fail-closed до verified simulator |
| Sparse optimizer | PARTIALLY_IMPLEMENTED | Работает на малом deterministic/mock scope |
| Regional / plateau / discrete search | PARTIALLY_IMPLEMENTED | Есть генератор, но regions и параметры не validated на Model Z |
| Differential Evolution | PARTIALLY_IMPLEMENTED | Utility для optional selected-well refinement, default off |
| Risk / uncertainty / OOD | PARTIALLY_IMPLEMENTED | Metadata и штрафы есть, calibration нет |
| MAS roles | SCAFFOLD_ONLY | Enum/traces, не пять автономных агентов |
| OfflineFieldCoordinator | IMPLEMENTED | Реально запускает numerical tools детерминированно |
| ToolDrivenLlmCoordinator | SCAFFOLD_ONLY | Protocol/wrapper, concrete LLM отсутствует |
| Production agent | SCAFFOLD_ONLY | Planning trace, не самостоятельный анализ |
| Injection/PPD agent | SCAFFOLD_ONLY | Planning trace, не самостоятельный анализ |
| Constraint/Safety agent | PARTIALLY_IMPLEMENTED | Реальная проверка в tool, отдельного агента нет |
| Economics/Verification agent | PARTIALLY_IMPLEMENTED | Реальная CHDD проверка в tool, отдельного агента нет |
| FastAPI | NOT_IMPLEMENTED | Используется stdlib HTTP server |
| Local API/UI | PARTIALLY_IMPLEMENTED | Только status и synthetic demo |
| GitLab CI | IMPLEMENTED | Install, pytest, compileall, pip check |
| Docker | PARTIALLY_IMPLEMENTED | Файл есть, daemon/build не проверены |
| region_mode spatial | IMPLEMENTED | Геометрическая группировка, не hydrodynamic model |
| Search horizon/baseline/top-K | IMPLEMENTED | Работает в optimize_scenario |

## 4. Что пока является scaffold / placeholder

- UnavailableModelZTruthEngine — намеренный blocker, а не simulator.
- KnownStubTrajectoryProvider — exact fixture lookup, а не физическая модель.
- StructuredReasoner и ToolDrivenLlmCoordinator — контракт и guardrail,
  не подключённый LLM.
- Production/Injection traces — описание предполагаемой роли, не agent logic.
- Prompt files — короткие guardrails, не работающий prompt/tool loop.
- DifferentialEvolution — capability, которая не является обязательной частью
  обычного scenario path.
- surrogate и model_z provider factory branches — fail/unavailable paths.
- UI — local smoke surface без сценарного редактора и истории runs.

## 5. Что отсутствует

- Verified unchanged-Model-Z simulator execution.
- Model Z trajectory labels и quality benchmark.
- Полный machine-readable organizer validation contract.
- Concrete live LLM, Polza.ai, agent-agent communication и tool loop.
- DeepSeek Harness, MCP и внешний transport adapter.
- Submission UI с результатами, diagnostics, traces и history.
- Доказанная high-fidelity NPV и simulator-verified schedule.
- Калибровка risk penalties, OOD thresholds и region semantics.

## 6. Что переусложнено

Для текущей интеграционной задачи codebase уже содержит graph features,
active learning, ensemble/OOD, DE и MAS prompt boundary. Они изолированы и
тестируются, поэтому срочное удаление не нужно. Но они создают ощущение
готового продукта, хотя real data path отсутствует.

RunResult одновременно содержит *_chdd_m и alias *_npv_m; это удобно для
совместимости, но терминологически опасно. В новой UI схеме следует оставить
один canonical name и явно указать, что CHDD authority применён к trajectory.

## 7. Что НЕ стоит сейчас реализовывать

В рамках freeze-review сейчас не реализуются Polza.ai, новый LLM, MCP server,
DeepSeek Harness, MARL, новая физика, второй economic scorer, новый optimizer,
sparse/plateau tuning на выдуманных bounds, новые регионы или training pipeline
без labels. Submission UI также не расширяется в рамках этого аудита.

Это ограничение scope freeze-review, а не решение отложить целевое решение до
после хакатона. Functional live LLM/MAS и submission UI должны попасть в
submission work; DeepSeek Harness и MCP могут быть реализованы условно после
spike. Polza.ai остаётся provider option, а не обязательной архитектурной
зависимостью. MARL, новый optimizer и новая physics остаются DEFERRED.

## 8. Главные технические риски

1. Synthetic provider может создать ложное ощущение физической эффективности.
2. Unknown organizer limits могут пропустить недопустимый final schedule.
3. Provider metadata и units должны быть проверены teammate model, особенно
   monthly totals, pressure units и version provenance.
4. Catch-all failure boundary в CandidateEvaluator сохраняет evidence, но может
   скрыть программную ошибку без отдельного error telemetry.
5. В facade вручную переданный evaluator может быть собран с provider, отличным
   от self.provider; это риск рассинхронизации статуса и расчёта.
6. Same-date parser rule описывает только project-supported subset и не заменяет
   полную Eclipse semantics.

## 9. Главные риски по срокам

Критический путь зависит от внешнего simulator/labels, а не от очередного
refactor. Поздняя выдача surrogate без conformance test сломает units,
horizon или provenance. Публикация больших organizer assets без решения о
правах может задержать GitLab release. Полная UI и live MAS легко поглотят
время, не повышая numeric validity.

## 10. Готовность численного ядра

Статус: PARTIALLY_IMPLEMENTED.

CandidateEvaluator — рабочая authority boundary: сначала ConstraintEngine,
затем TrajectoryProvider, затем official CHDD и risk-adjusted score. Доменная
валидация и deterministic tests есть. Нет доказательства физической
корректности trajectory на Model Z и полного набора organizer constraints.

## 11. Готовность optimizer

Статус: PARTIALLY_IMPLEMENTED.

Baseline-relative sparse hierarchy, event generation, plateau window, regions,
independent producer/injector factors, selected well, cache, dedup, budgets и
deterministic seed реально используются в offline scenario. DE доступен
опционально. Тюнинг на Model Z, масштабирование и качество optimum не
подтверждены.

## 12. Готовность surrogate integration

Статус: BLOCKED.

Teammate model сможет подключиться без изменения optimizer, CHDD, constraints и
MAS, если отдаст TrajectoryProvider: typed predict, status, обязательные
fields, verified units, provenance, provider/model/dataset versions и typed
failures. Сейчас нет verified labels и model artifact, поэтому real surrogate
не готов.

## 13. Готовность MAS

Статус: SCAFFOLD_ONLY.

Есть role enum, typed intents, analytics, traces, coordinator и facade.
Реального autonomous role reasoning, agent-agent messages, live tool loop и
LLM client нет. Корректное название стадии: подготовленный доменный и
инструментальный boundary для будущей MAS.

## 14. Готовность к DeepSeek Harness / MCP

Статус: SCAFFOLD_ONLY для domain boundary, NOT_IMPLEMENTED для Harness/MCP.

ScenarioBrief, intents, compiler, facade, stable JSON и authority
restrictions уже задают минимальную будущую поверхность. Harness и MCP ещё не
подключены. Минимальное будущее MCP: read-only analytics,
compile_search_plan, evaluate_candidate, run_optimization,
get_run_result. Transport не должен содержать business logic.

## 15. Готовность API/UI

Статус: PARTIALLY_IMPLEMENTED.

Есть CLI status, inspect-model-z, demo, optimize --scenario, serve, а также
GET /api/status и POST /api/demo. Страница показывает blocker и запускает demo.

Нет ввода scenario/provider/MAS mode, baseline-vs-optimized dashboard,
delta NPV/CHDD, runtime diagnostics, traces, top candidates, schedule changes,
run history и download controls. Это не submission UI.

## 16. Готовность к NPV experiments

Статус: PARTIALLY_IMPLEMENTED.

Baseline и optimized считаются одинаковым OfficialChddAdapter, delta и
percent report существуют, а zero baseline должен давать отсутствие percent
вместо деления на ноль. Negative baseline не получает отдельной economic
interpretation; это нужно явно проверить на реальных данных.

Synthetic/stub labels и результаты должны оставаться маркированными. Ни один
текущий run не является high-fidelity NPV experiment.

## 17. Готовность к GitHub/GitLab release

Статус: PARTIALLY_IMPLEMENTED.

Source tree и ignore policy чистые, remotes ожидаемые, CI minimal, originals не
изменены, secret scan отрицательный. Release ещё не завершён: working tree
не закоммичен, assets крупные и organizer redistribution permission неизвестно.
Private team GitLab и public repository нельзя считать одинаковыми.

## 18. Рекомендованный минимальный план доработки

1. Получить verified unchanged-Model-Z execution или официально закрыть
   submission claim, не меняя originals.
2. Подключить teammate model через provider contract и reusable conformance
   tests; отдельно проверить units, horizon, provenance и failure behavior.
3. Внести machine-readable validation limits и прогнать final schedule через
   organizer validation.
4. Реализовать functional live LLM/MAS path с теми же typed intents, compiler,
   constraints, provider и CHDD authority.
5. Добавить submission UI для scenario, report, diagnostics и artifact download.
6. При необходимости провести небольшой DeepSeek Harness spike; при
   подтверждённом использовании добавить Harness и MCP как transport/tool
   details. Polza.ai рассматривать только как provider option.
7. После этого провести NPV comparison и зафиксировать evidence с seed,
   versions и artifact hashes.

## 19. Что заморозить

Заморозить source boundary, CandidateEvaluator, official CHDD authority,
provider contract, report schema, parser supported subset, fail-closed Model Z
policy и запрет на direct LLM rates/NPV. Не менять organizer originals. Не
превращать research priors в hard constraints.

## 20. Итоговый verdict

Статус проекта: PARTIALLY_IMPLEMENTED.

CORE_INTEGRATION_READY = true и offline sparse path готовы к human review.
REAL_SURROGATE_READY = false, REAL_LLM_MAS_READY = false,
HIGH_FIDELITY_MODEL_Z_VERIFIED = false, UI_READY = false,
SUBMISSION_READY = false. Проект можно передавать на freeze review и
дальнейшее подключение внешних evidence, но нельзя называть production- или
Model Z high-fidelity решением.

# Статус KT2

Документ является текущей сводной матрицей Phase 5. Числа и flags ниже
отделяют проверенный локальный integration path от organizer-authoritative
high-fidelity evidence.

## Матрица готовности

| Область | Статус | Фактическое основание |
|---|---|---|
| Текущий Git repository | READY | Единственный редактируемый source — `src/aios_track2/`; organizer originals не менялись |
| Исходный код и tests | READY | `100 passed`, compileall и pip check проходят |
| Экспериментальные конфигурации | READY | `configs/kt2_surrogate_demo.json` и существующие development scenarios |
| Configured pipeline | READY | Scenario -> provider -> validation -> CHDD -> report -> schedule |
| Команда запуска | READY | `README.md` и `KT2_DEMO.md` содержат воспроизводимый CLI/API launch path |
| AIOS/MAS domain boundary | READY | Typed intents, `SearchPlanCompiler`, bounded authority |
| Live LLM agents | READY по Phase 4 evidence | Текущий повтор заблокирован локальным Polza HTTPS transport |
| README и документация | READY | Русский current documentation surface и отдельный архив evidence |
| Dockerfile | READY BY DESIGN | `torch` optional extra, artifact не запекается в image |
| Docker build/runtime | BLOCKED | Docker Desktop Linux engine недоступен на машине проверки |
| Scenario/config boundary | READY | JSON loader, horizon, provider и artifact path validation |
| Training source | PARTIAL | Код остаётся в upstream repository; provenance и команды зафиксированы |
| Current surrogate artifact | READY FOR PROVISIONAL USE | `WellST-v1`, artifact id `wellst-v1-48c39a794613` |
| Surrogate architecture | READY | WellST encoders, embeddings, GRU/set context и output head соответствуют artifact |
| Surrogate target function | READY | Provider предсказывает trajectory, не NPV |
| Train metrics | PARTIAL | В artifact есть aggregate metrics, split label для них отсутствует |
| Held-out/development metrics | BLOCKED | В локальном artifact нет однозначно labelled development evaluation |
| Surrogate -> CHDD path | READY FOR PROVISIONAL USE | `TrajectoryValidator`, CandidateEvaluator и official CHDD проходят |
| Model Z -> simulator -> CHDD | BLOCKED | Unchanged high-fidelity OPM Flow/PINCHREG path не подтверждён |
| Baseline CHDD | READY | Считается тем же `CandidateEvaluator` и `OfficialChddAdapter` |
| Organizer CHDD comparison | PARTIAL | Official implementation используется; Model Z parity не доказан |
| Автономный offline pipeline | READY | MAS-OFF deterministic run генерирует artifact и schedule |
| `wells_schedule.inc` | READY FOR PROVISIONAL USE | Writer и supported-subset parse-back проходят |
| API/UI | READY FOR OFFLINE USE | Status, catalog, run, history, report и download проверены |
| Планируемые функции | PARTIAL | Backlog отделяет MAS tuning, labels, HF replay и submission work |
| Final submission | BLOCKED | Нет HF Model Z evidence, organizer validation и final submission package |

## Канонический поток

```text
OptimizationScenario
  -> MAS ON/OFF
  -> typed intents / SearchPlanCompiler
  -> sparse optimizer
  -> ConstraintEngine
  -> TeamSurrogateTrajectoryProvider
  -> TrajectoryValidator
  -> CandidateEvaluator
  -> OfficialChddAdapter
  -> лучший candidate
  -> ModelZScheduleWriter / parse-back
```

Surrogate не назначает rates, не создаёт candidates, не проверяет constraints,
не считает NPV и не выбирает финальный schedule.

## Проверенный MAS-OFF результат

Команда:

```powershell
.\.venv\Scripts\aios-track2.exe optimize --scenario configs\kt2_surrogate_demo.json
```

Последний deterministic run:

```text
run_id               = kt2-surrogate-demo-run
provider             = team_surrogate
artifact_id          = wellst-v1-48c39a794613
fidelity             = provisional_pretrain
baseline_npv_m       = 26.27111324503103
optimized_npv_m      = 26.793632537225776
delta_npv_m          = 0.5225192921947439
trajectory_validated = true
validation_ready     = true
schedule_parseback   = true
provider_calls       = 8
```

Это provisional experiment signal. Он не является verified Model Z NPV.

## Readiness flags

```text
CURRENT_PRODUCT_PRESERVED = true
SURROGATE_UPSTREAM_AUDITED = true
SURROGATE_ARTIFACT_AVAILABLE = true
SURROGATE_ARTIFACT_VALIDATED = true
SURROGATE_CODE_READY = true
TEAM_SURROGATE_PROVIDER_READY = true
REAL_SURROGATE_INFERENCE_READY = true
REAL_SURROGATE_E2E_READY = true  # подтверждено для MAS-OFF
KT2_AIOS_READY = true
KT2_LLM_READY = true              # предыдущая Phase 4 acceptance; текущий повтор заблокирован сетью
KT2_SURROGATE_EVIDENCE_READY = true
KT2_PIPELINE_READY = true         # provisional offline pipeline
KT2_DOCKER_READY = false
KT2_CHDD_READY = true
KT2_ORGANIZER_CHDD_VERIFIED = false
HIGH_FIDELITY_MODEL_Z_VERIFIED = false
SUBMISSION_READY = false
KT2_READY_TO_PRESENT = false
```

Следующий шаг после устранения инфраструктурных блокеров — отдельная
acceptance MAS ON и затем controlled experiment matrix. Это не выполняется
автоматически в рамках документационного pass.

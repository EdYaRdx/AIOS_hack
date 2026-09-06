# Текущий статус проекта

## Phase 13 snapshot (2026-09-06)

Phase 13 добавляет production-candidate hardening и отдельный machine-readable
контракт readiness в [`experiments/phase13/`](../experiments/phase13/). Runtime
и provisional model integration готовы программно, но search quality и
physical evidence не закрыты. `max_selected_wells` подтверждён как bottleneck
bounded scope experiment; изменение optimizer default отклонено до новой
physical evidence. Docker strict OPM prerequisites доступны по Phase 13.1 dry
capability check, но новый replay не выполнялся.

```text
ENGINEERING_READY=true
MODEL_RUNTIME_READY=true
SEARCH_READY=false
PHYSICAL_EVIDENCE_READY=false
SUBMISSION_READY=false
```

Дата snapshot: 2026-09-06. Это короткий источник текущей истины. Исторические
phase/review/evidence документы сохраняются без переписывания и могут описывать
более ранние состояния.

## Что работает

```text
OptimizationScenario -> MAS (optional) -> SearchPlanCompiler
  -> sparse hierarchical optimizer -> ConstraintEngine
  -> TrajectoryProvider -> TrajectoryValidator
  -> OfficialChddAdapter / Official CHDD -> ranking
  -> RunResult -> wells_schedule.inc
```

`known_stub`, `synthetic_mock` и `team_surrogate` подключены к одной provider
boundary. `model_z` остаётся fail-closed. MAS ограничивает область поиска и не
владеет численной экономикой: controls создаёт optimizer, trajectory даёт
provider, а Official CHDD является единственным economic authority.

Канонический runtime-вход: 103 скважины, initial state `2007-01-01`,
224 месяца оптимизации и оценки. Текущий локальный artifact:
`wellst-v1-ec95df7f7c95`, WellST-v1, `provisional_pretrain`.

## Evidence

Для canonical `team_surrogate` benchmark при seed `42`:

| Режим | Baseline predicted CHDD | Best predicted CHDD | Delta | Search width |
|---|---:|---:|---:|---:|
| Narrow | 5185.243089 | 5233.225588 | 47.982499 | 2 |
| Recommended wide | 5185.243089 | 5235.051104 | 49.808016 | 16 |

Это predicted CHDD через Official CHDD по predicted trajectory. Это не
submission NPV и не доказательство physical uplift. Отдельная local strict-OPM
reference: `11773.948156824054`; подтверждённый strict-OPM uplift: `0.0%`.
High-fidelity organizer parity не подтверждена.

MAS runtime функционален, но подтверждённой полезности для objective нет:
`MAS_FUNCTIONAL=true`, `MAS_CONFIRMED_BENEFICIAL=false`. Optimizer не считается
глобально оптимальным: plateau относится только к исследованной области и
текущему artifact.

## Статусы

- **WORKING:** offline runtime, canonical scenario, presets, API/UI, Docker,
  provider contract, artifact validation, local acceptance workflow.
- **PROVISIONAL:** текущий WellST artifact, predicted CHDD и local strict OPM
  replay/conversion path.
- **VERIFIED:** project-owned Official CHDD adapter и технические hashes/schema
  checks. Это не organizer-native simulator verification.
- **BLOCKED:** high-fidelity Model Z, organizer parity и protected blind labels.
- **PENDING vNEXT:** новый artifact, independent split-labelled evidence,
  hard-negative acceptance и bounded strict-OPM confirmation.

## vNEXT acceptance

Новый artifact не заменяет champion автоматически. Команда получает путь к
каталогу artifact и запускает:

```powershell
\.venv\Scripts\aios-track2.exe surrogate-accept `
  --artifact-path artifacts\team_surrogate\<new-artifact>
```

Workflow создаёт `outputs/surrogate_acceptance/<artifact-id>/` с identity,
compatibility, benchmark JSONL, hard-negative JSONL, сравнением с champion,
machine-readable gate и summary. Weights не копируются. Рекомендация может
быть `PROMOTE`, `HOLD`, `REJECT` или `INCONCLUSIVE`, но без physical gate
predicted CHDD не может привести к promotion; ec95 остаётся champion.

Подробная процедура: [VNEXT_INTEGRATION_RUNBOOK.md](VNEXT_INTEGRATION_RUNBOOK.md).

## Ограничения и delivery

`.env`, keys, weights, `artifacts/`, generated `outputs/`, caches и build
metadata локальны и не входят в Git. `external/organizer/` immutable. Текущий
проект не заявляет `SUBMISSION_READY_NOW`: перед submission требуются
high-fidelity/organizer checks и новый surrogate decision.

Полная матрица release flags находится в
[RELEASE_READINESS.md](RELEASE_READINESS.md).

## Pre-model integration hardening (2026-09-05)

The runtime now records an explicit CHDD basis and organizer-derived economic
decomposition in every run report. The `replay` section records byte/logical
schedule hashes, parsed realized controls, and the semantic status
`SUPPORTED_SUBSET_PARSED_NOT_PHYSICALLY_REPLAYED`; duplicate same-date replay
segments fail closed. `aios-track2 chdd-audit --report <path>` is the
conservative claim gate.

The parity register is in `experiments/chdd_parity/`. It keeps Model Y,
tNavigator, Model Z full-history/rebased, and local strict-OPM references
separate by simulator and time basis. The Model Z rebase residual and missing
well49 evidence remain open blockers; no new physical uplift is claimed.

Self-audit: `experiments/pre_model_integration_review/self_audit.md` and
`self_audit.json`. Final software result for this pass: `154 passed`.

## 2026-09-05 parity closure audit

The independent workbook audit is recorded in
`experiments/chdd_parity/workbook_audit_20260905.json`. Model Y OPM versus
tNavigator is reconciled at CHDD, physical totals, event counts, annual FCF,
and economic-component level; the remaining limitation is causal simulator
attribution, not missing arithmetic. Model Z full-history and 2007-rebased
values are kept on separate time bases. The independently calculated rebase
residual is `95.63821691147677 M RUB` and remains open.

The public well49 evidence at commit
`2bf49f3918e06732190b5d50b5418b408c7b9f17` is summarized in
`experiments/chdd_parity/well49_evidence_audit_20260905.json`. The committed
summaries are useful evidence, but the referenced candidate schedules, replay
records, packages, and trajectory outputs are absent from that checkout. Its
conservative classification is `EVIDENCE_INCOMPLETE`; no physical `+137.66`
uplift is promoted.
## Phase 13.1 corrective addendum (2026-09-06)

The Phase 13.1 capability check distinguishes native `flow`/`opm`, Docker
daemon plus the audited pinned image, configured project runner, and required
Model Z inputs. In the current environment the Docker OPM path is executable at
the capability boundary, but this is not physical evidence: no new replay was
run. Search admission ordering was measured and documented without changing
optimizer defaults. See [`experiments/phase13/corrective_13_1/`](../experiments/phase13/corrective_13_1/).

## Phase 16 current review

The Phase 13 flags and physical-zero statement in this file are retained as a
dated snapshot. For the current state, use
[`phase16_final_review.md`](phase16_final_review.md) and
[`experiments/phase16/final_claim_manifest.json`](../experiments/phase16/final_claim_manifest.json).
Phase 14 recorded a provisional local strict-OPM incumbent, but it did not
close the high-fidelity Model Z or submission gates.

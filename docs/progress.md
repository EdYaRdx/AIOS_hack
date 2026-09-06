# Прогресс проекта

## Phase 13 — production-candidate hardening snapshot

Актуальный локальный пакет находится в
[`experiments/phase13/`](../experiments/phase13/), а machine-readable решение — в
[`experiments/phase13/production_readiness.json`](../experiments/phase13/production_readiness.json).
Phase 12 перепроверен по tracked evidence. Добавлены provenance `code_head`,
безопасная публичная выдача provider metadata и устойчивость inspector к
неполному artifact metadata.

Bounded scope probe подтвердил bottleneck `max_selected_wells`: при fixed width
16 и total budget 16 выбранный scope равен 2/5/8/12 для значений 2/5/8/12,
а challenger slots остаются равны 15. Это search-quality evidence, а не NPV
evidence; optimizer default не менялся. В текущей среде capability prerequisites
для Docker strict OPM доступны, но новый физический replay не запускался,
поэтому `PHYSICAL_EVIDENCE_READY=false` и `SUBMISSION_READY=false`.

Текущие независимые флаги: `ENGINEERING_READY=true`,
`MODEL_RUNTIME_READY=true`, `SEARCH_READY=false`,
`PHYSICAL_EVIDENCE_READY=false`, `SUBMISSION_READY=false`. `PUSHED=false`.

## Phase 13.1 corrective hardening (2026-09-06)

The targeted corrective pass is recorded in
[`experiments/phase13/corrective_13_1/`](../experiments/phase13/corrective_13_1/).
It adds typed strict-OPM capability diagnostics, checkout provenance
(`code_head`, `code_dirty`, and an optional cheap diff hash), server-side
traceback logging for unexpected API failures, and ensemble path-redaction
coverage. The scope probe now records raw/admitted action-family and well
distributions. Its deterministic stop-first admission effect is a search-policy
diagnostic, not an optimizer bug, and no production default changed.

The current dry check reports `STRICT_OPM_DOCKER_AVAILABLE=true` and
`STRICT_OPM_EXECUTABLE=true` because the pinned image and inputs are present;
`PHYSICAL_EVIDENCE_READY=false` remains correct because no new Flow replay was
run. `PUSHED=false`.

## Phase 12 — multi-surrogate integration snapshot

Актуальный evidence package находится в
[`experiments/phase12/`](../experiments/phase12/), а полный decision snapshot —
в [`experiments/phase12/final_status.md`](../experiments/phase12/final_status.md).
Интегрированы и проверены software-контракты для `wellst-v1-6d2320a08a0a` и
трёхчленного aggressive ensemble; `wellst-v1-ec95df7f7c95` сохранён как
rollback/reference. Все модели сравниваются на одном frozen CandidateSet.

По текущему provisional screen ensemble является explorer, 6d232 —
conservative checker, а рекомендуемая product policy —
`CONSENSUS_POLICY/HOLD`. Это не promotion и не physical result. Из шести
совместимых исторических strict-OPM записей все имеют неположительный delta,
поэтому physical schedule incumbent остаётся baseline.

Search bottleneck локализован: при `max_selected_wells=2` генератор выбирает
только wells `6` и `76`; width `2/16/32` меняет admitted count, но не scope.
Search tuning отложен до новой physical evidence. `PUSHED=false`.

Текущий canonical snapshot: 2026-09-05. Ниже сначала зафиксировано решение,
которым следует пользоваться; старые phase notes сохранены в Git history и
campaign evidence.

## Текущее решение

```text
CURRENT_NUMERICAL_CAMPAIGN_CLOSED = true
NUMERICAL_SEARCH_PLATEAU          = true (explored region/current surrogate)
PRODUCT_RUNTIME_UNCHANGED         = true
CURRENT_SURROGATE_UNCHANGED       = true
BLIND_TOUCHED                     = false
WAIT_FOR_NEW_SURROGATE            = true
```

Текущий strict-OPM incumbent через Official CHDD: `11773.948156824054`.
Кампания HYP-002...HYP-010 дала 6 strict-OPM replays, 3 screening-only cases
и 0 confirmed improvements. Best surrogate screen — HYP-007; durable registry
pointer — HYP-010. Они не являются promoted physical winner.

## Что завершено

- Core integration hardening: provider contract, parser audit, scenarios,
  conformance tests и fail-closed provider factory.
- Runtime wiring: SearchPlan, horizon/regions, independent producer/injector
  actions, baseline evaluation, top candidates и stable RunResult.
- LLM/MAS boundary: typed planners, bounded tools, provenance и authority
  separation; numerical authority осталась у optimizer/constraints/CHDD.
- Numerical hardening: explicit unknown constraints, trajectory gate, repairs,
  performance diagnostics, packaging и secret policy.
- WellST artifact `wellst-v1-ec95df7f7c95`: current provisional integration,
  direct inference и 103x224 full-horizon acceptance.
- Strict OPM lane: pinned upstream pipeline, local baseline replay и
  surrogate-to-OPM promotion/rejection evidence.
- Phase 9 handoff: campaign evidence, semantic-collapse audit, hard negatives,
  targeted data request, split policy и vNext contract.

## Текущие границы

`known_stub` и `synthetic_mock` — offline development paths. `team_surrogate` —
provisional predicted trajectory. Strict OPM — provisional local physical replay.
Ни один из этих путей не подтверждает organizer-native high-fidelity Model Z,
parity или submission NPV. `OfficialChddAdapter` остаётся единственным
экономическим authority.

## Следующий шаг

Суррогатная команда получает
[SURROGATE_TEAM_START_HERE.md](SURROGATE_TEAM_START_HERE.md) и пакет
[`experiments/surrogate_handoff/phase9_campaign_01/`](../experiments/surrogate_handoff/phase9_campaign_01/).
До появления vNext не запускать новую campaign на текущем surrogate и не
проводить MAS ablation без отдельного запроса.

После возврата artifact product-side Phase 10 выполняет manifest/hash и schema
checks, initial-state compatibility, direct/full-horizon inference,
TrajectoryValidator, trajectory constraints, Official CHDD, hard-negative
comparison, old-vs-new evaluation, малый MAS-OFF search, Docker/API/UI smoke и
promotion decision.

## Phase 10 pre-vNext benchmark

Канонический benchmark уже зафиксирован в
[`experiments/surrogate_benchmark/phase10_pre_vnext/`](../experiments/surrogate_benchmark/phase10_pre_vnext/):
103 wells, real initial state `2007-01-01`, 224 months, текущий artifact
`wellst-v1-ec95df7f7c95`. Выполнены MAS OFF/ON пары для seeds `42/43/44` и
проверка горизонтов `12/48/120/224`. Результаты являются surrogate-predicted
CHDD через Official CHDD и не заменяют strict OPM evidence. MAS функционален,
но полезное улучшение objective не подтверждено; текущий surrogate и optimizer
не изменялись.

## Исторические материалы

Phase 1–8 notes и старые review сохранены как evidence в Git history,
`docs/internal/`, `docs/release_snapshot.md` и
`docs/autonomous_npv_campaign.md`. Их даты и цифры не следует смешивать с
текущим snapshot выше.

Pre-vNEXT acceptance workflow и release flags вынесены в
[PROJECT_STATUS.md](PROJECT_STATUS.md), [VNEXT_INTEGRATION_RUNBOOK.md](VNEXT_INTEGRATION_RUNBOOK.md)
и [RELEASE_READINESS.md](RELEASE_READINESS.md).
# Phase 13.1 corrective hardening (2026-09-06)

The targeted corrective pass is recorded in
[`experiments/phase13/corrective_13_1/`](../experiments/phase13/corrective_13_1/).
It adds a typed dry strict-OPM capability result, checkout provenance
(`code_head`, `code_dirty`, and an optional cheap diff hash), server-side
traceback logging for unexpected API failures, and ensemble path-redaction
coverage. The scope probe now records raw/admitted action-family and well
distributions. Its deterministic stop-first admission effect is a search-policy
diagnostic, not an optimizer bug, and no production default changed.

The current dry check reports `STRICT_OPM_DOCKER_AVAILABLE=true` and
`STRICT_OPM_EXECUTABLE=true` because the pinned image and inputs are present;
`PHYSICAL_EVIDENCE_READY=false` remains correct because no new Flow replay was
run. `PUSHED=false`.

# Phase 14 physical search and NPV research (2026-09-06)

Phase 14 is closed as a bounded research pass. Four new sequential strict-OPM
replays completed in the pinned local compatibility lane and were scored by
`OfficialChddAdapter`. The best new candidate, injector well 6 at rate 200,
scored `11918.286708230084` M RUB against the common physical baseline
`11773.948156824054` M RUB: `+144.3385514060301` M RUB (`+1.2259146166052466%`).
The other three new candidates were also positive, but H14-001 remains the
research incumbent.

The structural screen evaluated `CURRENT_ORDER`, `WELL_DIVERSIFIED`,
`ACTION_BALANCED` and `WELL_AND_ACTION_DIVERSIFIED` at scopes `2/5/8/12`.
The current admission order becomes stop-heavy as scope grows; this remains a
research diagnostic and was not promoted to production. The surrogate policy
remains `HOLD`. Official CHDD decomposition and annual timing analysis are
recorded in `experiments/phase14/`; causal counterfactual sensitivity was not
run. Organizer originals and `BLIND` were untouched. `PUSHED=false`.

# Phase 15 product experience (2026-09-06)

The experiment console received a product-experience pass in
[`phase15_ui_review.md`](phase15_ui_review.md). The UI now presents independent
readiness gates, a pre-run context, predicted/physical evidence boundaries,
changed-well summaries, Official CHDD economics, top candidates, diagnostics,
run history and safe actionable errors. The existing API, optimizer, provider
contracts and economic authority were preserved.

The supplied Figma page was inspected and has an empty canvas, so there is no
concrete design layer to align against: `FIGMA_INSPECTED=true` and
`FIGMA_ALIGNED=false`. Source-backed host and read-only Docker-mounted UI
smokes passed (`DOCKER_UI_PASS=true`); no fresh production image build was
claimed. `READY_FOR_FINAL_PREPRODUCTION_PASS=true`. `PUSHED=false`.

# Phase 16 final pre-production review (2026-09-06)

The final audit is recorded in [`phase16_final_review.md`](phase16_final_review.md),
with the claim contract in
[`experiments/phase16/final_claim_manifest.json`](../experiments/phase16/final_claim_manifest.json)
and the requirements matrix in
[`phase16_requirements_matrix.md`](phase16_requirements_matrix.md). The
canonical 103 x 224 predicted run was repeated with identical candidate,
scores and schedule hashes. Phase 14 H14-001 remains the provisional local
strict-OPM physical incumbent; it is not a product-path or organizer-native
high-fidelity claim. `PREPRODUCTION_READY=true`,
`SUBMISSION_READY_NOW=false`, and `PUSHED=false`.
## Phase 17: physical verification productization (2026-09-06)

Phase 17 adds a manifest-approved H14-001 physical verification contract. The
normal optimizer remains surrogate-backed; `verify-golden-physical` composes
the existing pinned strict-OPM replay runner in a separate lane and scores
through Official CHDD. The API/UI expose capability, request and result routes
without accepting arbitrary schedule paths.

The golden schedule is byte-preserved and the parser audit records 186 changed
monthly controls for injector well 6. The local incumbent remains
`PROVISIONAL_STRICT_OPM`: `11918.286708230084` M RUB versus
`11773.948156824054` M RUB. This is not organizer-native validation.

The external `team_surrogate` artifact now has a machine-readable delivery
manifest and `artifacts status|verify` checks. The submission package contains
the contract, not ignored model weights.

## Phase 17 release closeout (2026-09-06)

The H14-001 golden physical verification was independently reproduced twice:
both runs returned `11918.286708230084` M RUB, with absolute difference `0.0`
and all identity/control/Official CHDD checks passing. Implementation commit:
`4ce88f273c6a3e7b886b7c877068a2a13394d532`.

The release package was built from the implementation state, a clean local
clone reproduced the offline known-stub path, and `aios-track2:phase17` built
and served the API/UI smoke successfully. The package intentionally contains
the artifact delivery manifest rather than ignored surrogate weights.
`SUBMISSION_READY_NOW=false` remains correct because organizer-native parity,
protected validation and external artifact delivery are still open.

The final deterministic release archive was built from commit
`f678acaf411d410a8379596ba4ecacbbfff08a99` and recorded as
`RELEASE_PACKAGE_SHA256=cc88108fc70b5ebee9c8aa594b9345e7195c39daf269f5a84f425c535238b6af`.
The receipt commit is documentation-only; the archive package manifest points
to the source commit used for its reproducible contents.

## Phase 18: authoritative release state (2026-09-06)

Phase 18 supersedes the Phase 16 and Phase 17 release snapshots with one
current manifest at [`experiments/final_claim_manifest.json`](../experiments/final_claim_manifest.json).
The complete release receipt, artifact fail-closed checks, package scope,
clean-clone/package/Docker validation and final flags are recorded in
[`experiments/phase18/final_status.md`](../experiments/phase18/final_status.md)
and [`experiments/phase18/final_status.json`](../experiments/phase18/final_status.json).
The freeze is internally ready, while `SUBMISSION_READY_NOW=false` remains
correct until the external artifact and organizer-native validation blockers
are closed. No Phase 18 push is part of this snapshot.

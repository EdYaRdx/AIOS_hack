# FINAL DOCUMENTATION REVIEW — audit result

## Sources reviewed

### Repository and provenance
- Branch defense-materials, freeze commit 68fff03c2184c83cee5b165884046e4fd67704dd, current candidate docs and defense pack.
- Frozen implementation paths: MAS/live roles and contracts; runtime optimize; SearchPlanCompiler/search generator/Beam Search; surrogate backend/contracts; schedule and trajectory constraints; OfficialChddAdapter; UI routes.
- All Accepted ADRs in docs/decisions/ were read before describing architecture boundaries.
- Organizer preserved CHDD implementation and project-side requirements/materials in docs/organizer and external/organizer.
- Canonical WellST artifact wellst-v1-ec95df7f7c95, config, manifest and metrics.
- Local final ignored packet outputs/post_freeze_final_case/final_delivery, including schedule, manifest, audit, converted OPM case and raw trajectory output.
- Distinct tracked experiments/final_submission R1 packet.
- Classical Model_Z_Validation_max_sch.inc, inspected read-only from local Downloads; its SHA-256 is recorded in the master dossier and it is not tracked in this repository.
- Published event page: https://blueskyresearch.ru/hackathon_aios. It does not provide the exact result table used in this defense pack.
- OPM Flow Reference Manual for metric BHP units: https://opm-project.org/wp-content/uploads/2022/05/OPM_Flow_Reference_Manual_2022-04_Rev-0_Reduced.pdf
- User-provided final memo/screenshots and task-supplied result values.
- Cross-document search of repository Markdown for result values, historical candidate IDs, simulator-spread claims and surrogate/finality language. 109 Markdown files were scanned; historical phase/research records remain historical records rather than being rewritten.

The following user-facing documents now carry an explicit supersession/scope notice because they describe the older R1 app registry, claims map, demo or release snapshot: root README.md; docs/DEMO_5_MIN.md; docs/demo-and-defense.md; docs/evaluator-briefing.md; docs/evaluator_ui_runbook.md; docs/physical-verification.md; docs/release-readiness.md; docs/EVALUATOR_BRIEF.md; docs/JUDGE_QA.md; docs/limitations.md; docs/evidence-map.md; docs/mas-search-policy.md; docs/user-guide.md; docs/ui-production-review.md; docs/api.md. The older historical snapshot docs/RELEASE_READINESS.md already labels itself historical.

Cross-document number classification: 4666.4 / 4678.4 and 5102.7 / 5141.3 occur as organizer-validation values in the refreshed defense materials only; 4544.521476075557 is the distinct local CANDIDATE_SAFE replay; 11919.928708790138 / 11773.948156824054 are the historical R1 research pair. R1 values also remain in the explicitly scoped user-facing notices above and in date-stamped/campaign records docs/autonomous_npv_campaign.md, docs/CHDD_AND_REPLAY.md, docs/economics-and-chdd.md, docs/final_status.md, docs/h14-evidence.md, docs/KT2_STATUS.md, docs/KT2_SURROGATE_STATUS.md, docs/phase16_final_review.md, docs/progress.md, docs/PROJECT_STATUS.md, docs/reproducibility.md, docs/review_current_state.md and docs/SURROGATE_TEAM_START_HERE.md. Those records were retained rather than rewritten; their values are historical evidence and are not promoted to the final candidate.

### Separate UI review evidence
The committed ui branch was read-only inspected. Existing UI review documents/fixes available in local stash were reviewed but are not present on origin/ui. The stash was preserved; no stash changes were applied.

## Confirmed claims

- Freeze and declared candidate/schedule/base hashes are recorded consistently.
- Official validation, local final replay and historical research are distinct evidence surfaces.
- MAS role contracts contain bounded intent, not final numerical rates.
- Live calls are role-scoped; exact external call count can exceed three.
- OfflineTypedMasRunner and deterministic exception fallback are different code paths.
- Coordinator conflict/acceptance metadata is not automatically a downstream veto.
- SearchPlanCompiler constrains plan scope; BeamSearchOptimizer is the ordinary primary search path; DifferentialEvolution is optional utility.
- The canonical WellST artifact is provisional_pretrain; blind metrics are null; there is no adjacent split manifest; recorded metrics are not test accuracy.
- Schedule-level and trajectory-level constraints are separate; compensation ratio is preference/diagnostic.
- OfficialChddAdapter delegates economics to preserved organizer implementation.
- Classical vs candidate values in the table are schedule setpoints, not realized physical trajectories.
- Local ignored delivery packet says ready_to_upload, not organizer receipt.

## Corrected claims

- Replaced claims of “all final local gates PASS” with a BHP unit HOLD. The profile threshold is 50 atm = 50.6625 bara; local raw trajectory evidence records active producer 50.0 bara. Prior audit compared both numeric 50 values without conversion.
- Rewrote Coordinator authority: selected scope is reflected in intents; trace metadata is not presented as proven hard veto.
- Distinguished offline typed MAS from deterministic live-error fallback.
- Replaced “continuous optimizer is the main path” with sparse hierarchical candidate generation/Beam Search as primary and DifferentialEvolution as optional.
- Replaced high-fidelity/test-accuracy language with provisional artifact status and explicit split caveats.
- Recast Classical control comparison as schedule-level setpoints; no realized production/injection claim.
- Separated organizer validation, local CANDIDATE_SAFE replay, and historical R1 campaign.
- Corrected the only allowable simulator-spread interpretation to this-case OPM↔tNavigator difference, not universal stability or accuracy.
- Demo instructions now reflect committed UI routes and warn that the committed ui branch is stale against local uncommitted UI review fixes.

## Removed claims

Removed/forbidden claim categories in the reviewed defense pack:
1. AIOS is economically better than Classical.
2. The smaller two-simulator spread proves universal accuracy/stability/physical superiority.
3. MAS caused CHDD uplift.
4. WellST has high-fidelity or blind/test accuracy.
5. DifferentialEvolution is the primary production optimizer.
6. LLM selects final rates or calculates authoritative CHDD.
7. A specific injector caused a quantified CHDD/production delta.
8. Local CANDIDATE_SAFE passed every physical gate.
9. Historical R1 CHDD/uplift is a submission result.
10. Local replay CHDD equals organizer validation.
11. Final packet receipt or acceptance is implied by ready_to_upload.
12. Post-freeze search with zero evaluations produced/scored the final candidate.
13. Schedule setpoints are described as realized production/injection.

## Unverified claims

These are explicit TODOs, not silently asserted:
1. Primary organizer result table/receipt for exact CHDDs and Track 2 rank.
2. Receipt proving final packet upload/acceptance and binding it to the final schedule SHA.
3. Corrected unit-aware final BHP constraint report/replay.
4. Exact local final replay CHDD configuration tied to its manifest.
5. Provenance/lineage showing which search produced CANDIDATE_SAFE.
6. Matching AIOS/Classical physical trajectories and realized production/injection deltas.
7. Independent WellST split semantics and blind/high-fidelity metrics.
8. Current UI review fixes merged/published on origin/ui and demo labels synchronized.
9. Final run host hardware, normalized performance and per-cycle/API cost.

## Hypotheses kept explicitly labelled

- Different injection allocation/timing may contribute to the CHDD gap.
- WellST error, bounded candidate coverage and search budget may contribute to Classical's higher result.
- Petroleum mechanisms (injectivity, pressure support, displacement front, response lag, drawdown) explain why schedule allocation can matter.
- None is causal evidence for this candidate without matched physical replay and ablation.

## Organizer requirements coverage

Formal objective, constraints, architecture, MAS, optimizer, surrogate, CHDD and reproducibility are covered in the pack. Coverage is **PARTIAL** overall: exact organizer result source, packet receipt, corrected BHP status, common physical trajectories, independent blind split and current UI synchronization remain missing or unresolved. The evidence matrix marks each requirement separately.

## Remaining TODO before defense

1. Obtain and attach organizer result table/receipt.
2. Re-run or recalculate BHP checks with explicit bara↔atm conversion; reconcile the 50.0 bara observation against the 50 atm minimum.
3. Bind exact CHDD config, candidate schedule hash, converted-base hash, simulator version and replay output in one manifest/evidence packet.
4. Obtain final packet upload receipt.
5. Establish final candidate lineage.
6. For any production/injection explanation, run matched schedules and compare trajectories; perform controlled ablations before causal language.
7. Add a split manifest and independent high-fidelity/blind evaluation for WellST.
8. Publish UI fixes through authorized process; re-run demo on exact build.
9. Measure hardware/resources/API cost if those claims appear in slides.

## Recommended pitch narrative

«Мы построили AIOS для Model Z, где role-scoped agents задают bounded search intent, численный optimizer формирует controls, WellST ускоряет trajectory screening, а сохранённый organizer CHDD оценивает экономику. Переданные organizer validation values дают третье место Track 2, но Classical выше по CHDD в этом case. Мы показываем отличие schedules без причинного overclaim. Воспроизводимость candidate связана с hashes и локальным OPM replay; при этом BHP audit требует исправленной unit-aware проверки. Следующий шаг — закрыть этот gate и выполнить matched trajectory/ablation analysis».

## Audit conclusion

Документационный комплект стал internally consistent и пригоден для подготовки защиты с явно маркированными caveats. Он **не означает**, что physical BHP gate, organizer receipt, result provenance, candidate lineage или UI synchronization уже закрыты. До устранения этих вопросов нельзя рекламировать local final candidate как полностью подтверждённый физический submission.

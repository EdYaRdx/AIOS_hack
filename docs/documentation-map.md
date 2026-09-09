# Documentation inventory and classification

## Rule

Current user-facing truth is only the active set below. Any path not listed as
active is reference, evidence, historical or superseded. Historical files are
preserved; they are not a second instruction set.

## Active product documentation

| Path | Class | Role |
|---|---|---|
| <code>README.md</code> | ACTIVE PRODUCT DOC | front door and quick start |
| <code>docs/README.md</code> | ACTIVE PRODUCT DOC | navigation and source-of-truth map |
| <code>docs/getting-started.md</code> | ACTIVE PRODUCT DOC | fresh checkout/install/start |
| <code>docs/architecture.md</code> | ACTIVE PRODUCT DOC | current runtime architecture |
| <code>docs/user-guide.md</code> | ACTIVE PRODUCT DOC | evaluator/UI workflow |
| <code>docs/evaluator_ui_runbook.md</code> | ACTIVE PRODUCT DOC | evaluator-facing UI path and claim boundaries |
| <code>docs/evaluator-briefing.md</code> | ACTIVE RELEASE DOC | demo sequence, evidence levels and tracker handoff |
| <code>docs/demo-and-defense.md</code> | ACTIVE RELEASE DOC | five-minute demo, system story and claim boundaries |
| <code>docs/judge-qa.md</code> | ACTIVE RELEASE DOC | skeptical judge questions and evidence-grounded answers |
| <code>docs/evidence-map.md</code> | ACTIVE RELEASE DOC | claim-to-source map for defense and handoff |
| <code>docs/operator-guide.md</code> | ACTIVE PRODUCT DOC | operations, Docker, outputs |
| <code>docs/physical-verification.md</code> | ACTIVE PRODUCT DOC | strict OPM lane |
| <code>docs/h14-evidence.md</code> | ACTIVE EVIDENCE DOC | single H14 human-readable page |
| <code>docs/economics-and-chdd.md</code> | ACTIVE PRODUCT DOC | economic authority and semantics |
| <code>docs/artifacts.md</code> | ACTIVE PRODUCT DOC | artifact delivery contract |
| <code>docs/reproducibility.md</code> | ACTIVE RELEASE DOC | provenance and replay |
| <code>docs/api.md</code> | ACTIVE PRODUCT DOC | stable HTTP endpoints |
| <code>docs/troubleshooting.md</code> | ACTIVE PRODUCT DOC | real failures and fixes |
| <code>docs/requirements-compliance.md</code> | ACTIVE RELEASE DOC | conservative requirement matrix |
| <code>docs/limitations.md</code> | ACTIVE RELEASE DOC | claims policy and blockers |
| <code>docs/release-readiness.md</code> | ACTIVE RELEASE DOC | one current readiness document |
| <code>docs/release-candidate-runbook.md</code> | ACTIVE RELEASE DOC | one evaluator and handoff path |
| <code>docs/documentation-map.md</code> | ACTIVE RELEASE DOC | complete documentation inventory |

## Accepted decisions

| Path set | Class | Role |
|---|---|---|
| <code>docs/decisions/0001-*.md</code> through <code>0008-*.md</code> | REFERENCE | accepted architecture decisions; not user runbooks |
| <code>docs/decisions/README.md</code> | REFERENCE | ADR index |

Accepted ADRs are not duplicated into active guides. A change of decision needs
a superseding ADR.

## Technical reference

| Path set | Class | Role |
|---|---|---|
| <code>docs/CHDD_AND_REPLAY.md</code> | REFERENCE | detailed replay/economic contracts |
| <code>docs/trajectory_provider_contract.md</code> | REFERENCE | provider interface contract |
| <code>docs/data_contracts.md</code> | REFERENCE | domain data contracts |
| <code>docs/domain.md</code> | REFERENCE | domain model reference |
| <code>docs/constraints.md</code> | REFERENCE | constraint reference |
| <code>docs/llm_runtime.md</code> | REFERENCE | LLM/Polza transport reference |
| <code>docs/mas_architecture.md</code> | REFERENCE | detailed MAS boundary |
| <code>docs/mas-search-policy.md</code> | REFERENCE | bounded typed intents and evidence-backed admission policy |
| <code>docs/mas_tool_contract.md</code> | REFERENCE | tool facade contract |
| <code>docs/optimizer_search.md</code> | REFERENCE | optimizer/search details |
| <code>docs/strict_opm_replay.md</code> | REFERENCE | pinned upstream replay details |
| <code>docs/surrogate_integration.md</code>, <code>docs/surrogate_upstream.md</code> | REFERENCE | surrogate integration provenance |
| <code>docs/autonomous_npv_campaign.md</code> | REFERENCE | campaign storage/ledger reference |
| <code>experiments/campaign/README.md</code> | REFERENCE | campaign data layout |
| <code>experiments/chdd_parity/README.md</code> | EVIDENCE | parity register explanation |
| <code>experiments/search_width/phase10_ec95/README.md</code> | EVIDENCE | search-width evidence |
| <code>experiments/surrogate_benchmark/phase10_pre_vnext/README.md</code> | EVIDENCE | benchmark protocol |
| <code>experiments/surrogate_handoff/phase9_campaign_01/README.md</code> | EVIDENCE | surrogate handoff evidence |
| <code>experiments/phase12/README.md</code>, <code>phase13/README.md</code>, <code>phase14/README.md</code> | HISTORICAL | phase-specific evidence |
| <code>experiments/phase16/README.md</code> | HISTORICAL | phase-specific release audit |
| <code>experiments/phase17/README.md</code> | EVIDENCE | H14/artifact evidence snapshot |
| <code>experiments/phase19/*.md</code> | EVIDENCE | operational hardening evidence |
| <code>experiments/final_mas_search/*.json</code>, <code>final_status.md</code> | EVIDENCE | final MAS/search redesign packet and physical boundary |

## Historical and superseded docs

| Path set | Class | Why |
|---|---|---|
| <code>docs/internal/**</code> | HISTORICAL | prompts, reviews and research history |
| <code>docs/phase10_pre_vnext_benchmark.md</code> | HISTORICAL | superseded benchmark planning |
| <code>docs/phase15_ui_review.md</code>, <code>docs/phase16_*.md</code> | HISTORICAL | earlier UI/release snapshots |
| <code>docs/first_surrogate_experiments.md</code> | HISTORICAL | early experiment notes |
| <code>docs/experiments.md</code> | HISTORICAL | phase experiment index |
| <code>docs/progress.md</code> | HISTORICAL | phase progress log |
| <code>docs/backlog_to_submission.md</code>, <code>docs/blockers.md</code> | HISTORICAL | backlog/blocker snapshots |
| <code>docs/KT2_*.md</code> | HISTORICAL | KT2 status/demo snapshots |
| <code>docs/PROJECT_STATUS.md</code>, <code>docs/final_status.md</code> | SUPERSEDED SNAPSHOT | older current-status documents |
| <code>docs/RELEASE_READINESS.md</code> | SUPERSEDED SNAPSHOT | replaced by lowercase active release-readiness |
| <code>docs/release_snapshot.md</code>, <code>docs/repository_release.md</code> | HISTORICAL | earlier release hygiene/snapshot |

## Structured evidence

| Path set | Class | Role |
|---|---|---|
| <code>experiments/final_claim_manifest.json</code> | ACTIVE EVIDENCE | frozen numeric claims and authority policy |
| <code>experiments/phase17/*.json</code> | EVIDENCE | H14/artifact manifests and replay evidence |
| <code>experiments/phase18/*</code> | EVIDENCE | release receipt and reproducibility snapshot |
| <code>experiments/phase20/release_receipt.json</code> | ACTIVE RELEASE EVIDENCE | documentation-freeze package receipt |
| <code>experiments/phase12/**</code> through <code>phase14/**</code> | HISTORICAL EVIDENCE | preserved audits, sweeps and reviews |
| <code>experiments/pre_model_integration_review/**</code> | HISTORICAL EVIDENCE | pre-integration audit |
| <code>experiments/results/**</code>, <code>experiments/configs/**</code> | EVIDENCE | experiment inputs/results |
| <code>experiments/campaign/records/**</code>, <code>replays/**</code>, <code>evidence/**</code>, <code>promotions/**</code> | EVIDENCE | campaign ledger and imported/replay records |
| <code>experiments/chdd_parity/*.json</code> | EVIDENCE | arithmetic parity register, not truth replacement |
| <code>experiments/search_width/**</code>, <code>surrogate_benchmark/**</code>, <code>surrogate_handoff/**</code> | EVIDENCE | search/model research artifacts |

The classification uses directory globs deliberately: it covers every Markdown
and JSON document currently under <code>docs/</code> and <code>experiments/</code>
without pretending that a historical phase file is current product guidance.

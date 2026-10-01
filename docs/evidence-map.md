# Evidence map

> **Earlier campaign evidence map.** Rows about H14/R1 and predicted screening are historical/product-snapshot evidence; they do not identify CANDIDATE_SAFE. Use [the final defense evidence matrix](defense/08_EVIDENCE_MATRIX.md) for current claims and unresolved gates.

Use this map when preparing slides, speaking notes or a tracker handoff. The
safe wording column is the strongest wording supported by the current evidence.

| Claim | Safe wording | Primary source | Evidence level |
|---|---|---|---|
| Product purpose | Bounded MAS planning directs constrained well-control search, surrogate screens trajectories and Official CHDD ranks candidates | docs/mas_architecture.md, docs/economics-and-chdd.md | architecture |
| Canonical scenario | 103 wells, 224 monthly points, initial state 2007-01-01 | experiments/campaign/configs/baseline_real_initial_state_v1.json, tests/test_phase10_pre_vnext.py | scenario contract |
| Canonical path | The approved catalog path is experiments/campaign/configs/baseline_real_initial_state_v1.json | tests/test_phase10_pre_vnext.py, docs/evaluator_ui_runbook.md | API/UI |
| Current artifact | wellst-v1-ec95df7f7c95 is the declared provisional team_surrogate artifact | experiments/phase17/artifact_manifest.json, docs/artifacts.md | delivery contract |
| Artifact hash | The checkpoint is accepted only when its declared SHA-256 matches | experiments/phase17/artifact_manifest.json | fail-closed contract |
| Narrow baseline | Baseline predicted CHDD is 5185.243088568884 M RUB | experiments/submission_dry_run/final_status.json | predicted surrogate |
| Narrow best | Narrow best predicted CHDD is 5233.225587624789 M RUB | experiments/submission_dry_run/final_status.json | predicted surrogate |
| Narrow delta | Narrow delta is 47.982499055905464 M RUB under seed 42, budget 2 and width 2 | experiments/submission_dry_run/final_status.json | predicted surrogate |
| Wide-16 result | Wide-16 evidence is 5185.243088568884 to 5235.051104321841 M RUB | experiments/final_claim_manifest.json, experiments/search_width/phase10_ec95/width_sweep.jsonl | predicted surrogate |
| Wide-16 interpretation | Wide-16 is an expanded preset, not a width-only causal ablation | experiments/final_claim_manifest.json, docs/economics-and-chdd.md | evidence policy |
| Wide-16 winner | The recorded Wide-16 selected well is 76 | experiments/final_claim_manifest.json, docs/evaluator-briefing.md | predicted surrogate |
| Shared economics | Baseline and candidates are scored by the same OfficialChddAdapter / Official CHDD | docs/economics-and-chdd.md, docs/decisions/0001-use-official-chdd.md | authority contract |
| NPV period | The canonical AIOS-managed control period starts 2007-01-01 and spans 224 months | docs/economics-and-chdd.md, docs/evaluator-briefing.md | period boundary |
| H14 identity | H14-001 is candidate H14-001-consensus-injector-6-rate-200 | experiments/phase17/golden_physical_incumbent.json | physical manifest |
| H14 control | The intended physical control is injector 6 at RATE 200; baseline rates observed were 160/180 | experiments/phase17/golden_physical_incumbent.json | physical manifest |
| H14 baseline | H14 baseline Official CHDD is 11773.948156824054 M RUB | experiments/final_claim_manifest.json, experiments/phase17/product_reproduction.json | local physical |
| H14 candidate | H14 candidate Official CHDD is 11918.286708230084 M RUB | experiments/final_claim_manifest.json, experiments/phase17/product_reproduction.json | local physical |
| H14 uplift | H14 delta is 144.3385514060301 M RUB and uplift is 1.2259146166052466% | experiments/final_claim_manifest.json | local physical |
| H14 repeatability | Two reproductions had absolute difference 0.0 | experiments/final_claim_manifest.json, experiments/phase17/product_reproduction.json | local physical |
| H14 boundary | H14 is PROVISIONAL_STRICT_OPM and organizer-native parity is not confirmed | experiments/final_claim_manifest.json, experiments/phase17/golden_physical_incumbent.json | claim boundary |
| Strict OPM role | Strict OPM is an explicit verification lane, not the ordinary optimizer provider | docs/architecture.md, docs/physical-verification.md | authority boundary |
| MAS function | MAS_FUNCTIONAL=true means typed bounded planner outputs and traces work | experiments/phase17/review_pass1.md, tests/test_phase10_pre_vnext.py | runtime evidence |
| MAS benefit | Old MAS ON is not beneficial on the paired seed-42 test; the opt-in fixed typed policy reproduces the width-16 predicted surrogate result, but no physical benefit is claimed | experiments/final_mas_search/search_policy_comparison.json, experiments/final_mas_search/final_status.json | controlled evidence |
| MAS authority | MAS does not own final rates, trajectories or economics | docs/mas_architecture.md, docs/decisions/0006-harness-ready-mas-domain-boundary.md | architecture |
| Search boundary | SearchPlanCompiler remains between intents and optimizer | docs/mas_architecture.md, docs/api.md | architecture |
| Model roles | ec95 is legacy reference, 6d232 conservative checker, aggressive ensemble explorer | experiments/phase12/model_registry.json | model registry |
| Committee policy | Committee disagreement is a diagnostic acquisition signal, not calibrated uncertainty | experiments/phase12/committee_policies.json, experiments/phase13/committee_policy.json | model evidence |
| Model promotion | Surrogate policies remain HOLD without independent physical labels | experiments/phase14/model_policy_screen.json, docs/final_status.md | promotion policy |
| Schedule artifact | Canonical schedule is generated, hashed and read back in the supported subset | experiments/submission_dry_run/final_status.json | reproducibility |
| Schedule semantics | The canonical dry run recorded 224 dates, 23072 controls and zero overwritten same-date commands | experiments/submission_dry_run/final_status.json | parser evidence |
| Provider failure | Missing or wrong-hash artifact disables team_surrogate and fails closed | experiments/submission_dry_run/final_status.json, experiments/phase17/artifact_manifest.json | failure recovery |
| UI/API | Fresh host UI/API exposed the approved catalog and canonical run returned HTTP 200 | experiments/submission_dry_run/final_status.md | black-box run |
| Docker | Fresh package Docker build and no-artifact HTTP smoke passed | experiments/submission_dry_run/final_status.md | package acceptance |
| Package contents | Final package had 231 allowlisted files and zero extracted hash mismatches | package_manifest.json, experiments/submission_dry_run/final_status.md | release package |
| Secret safety | .env and POLZA_API_KEY are not shipped or returned by HTML/status surfaces | src/aios_track2/config.py, experiments/submission_dry_run/final_status.md | security check |
| Test result | Full current release suite passed with 207 tests | experiments/submission_dry_run/final_status.md | regression |
| Submission state | Engineering runtime is ready, but tracker NPV and organizer-native parity remain open | experiments/submission_dry_run/final_status.json, experiments/final_claim_manifest.json | release gate |

## Evidence-level vocabulary

Use these labels exactly:

- PREDICTED_SURROGATE: Official CHDD applied to a provisional provider
  trajectory.
- PROVISIONAL_STRICT_OPM: Official CHDD applied to a local pinned physical
  replay with explicit limitations.
- ORGANIZER_REFERENCE: an external or historical reference value, not proof of
  local native parity.
- SUBMISSION_NPV: use only after the organizer-native period, labels and
  validation path are confirmed.

## Presentation rule

Every slide number should carry its evidence level. Never put the predicted
canonical result and H14 physical result in one unlabeled uplift chart.

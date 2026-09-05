# Phase 12 evidence package

This directory contains the reproducible, product-side evidence for the Phase
12 multi-surrogate integration. It is a screening package, not a submission
claim and not a physical-model replacement.

## Reproduce

The attached artifacts are intentionally local and ignored by Git. Install
them under the paths recorded in `model_registry.json`, then run:

```powershell
python experiments/phase12/run_same_schedule_benchmark.py
python experiments/phase12/evaluate_committee_policies.py
```

The benchmark writes generated schedules and detailed reports under
`outputs/phase12/research/`. It never invokes strict OPM. `OfficialChddAdapter`
is used for every predicted economic score.

## Evidence map

| File | Purpose |
|---|---|
| `package_audit/` | archive, manifest, schema, hash and metric audit |
| `model_registry.json` | artifact identities, roles and promotion status |
| `historical_corpus.json` | compatible and excluded historical records |
| `same_schedule_reference.json` | compact frozen wide-16 comparison |
| `economic_diagnostics.json` | frozen comparison and labelled Official CHDD decomposition |
| `mas_ablation_reference.json` | seed-42 MAS OFF/ON evidence |
| `ranking_metrics.json` | compact historical ranking metrics |
| `committee_policies.json` | policy classes and conservative decision |
| `opm_topk_reference.json` | bounded physical-confirmation manifest |
| `search_policy_screen.json` | search bottleneck and bounded hypothesis screen |
| `requirements_matrix.md` | requirement-to-evidence audit |
| `self_audit_pass1.*` | first falsification pass |
| `adversarial_review.*` | five-perspective independent review |
| `corrective_pass.*` | fixes made after the reviews |
| `final_improvement_pass.*` | final low-risk improvement gate |
| `final_status.md` | current Phase 12 decision and flags |

## Interpretation

The legacy `ec95` artifact remains the rollback/reference model. The new
`6d232` artifact is a conservative checker and the three-member aggressive
ensemble is an explorer. None is promoted to physical authority. The physical
schedule incumbent remains the unchanged strict-OPM baseline because the
available six-case physical sample contains no positive strict-OPM delta.

The current search bottleneck is candidate scope: the generator repeatedly
selects wells 6 and 76 while `max_selected_wells=2`. Increasing the discrete
width changes the number of admitted schedules but does not broaden that well
scope. No optimizer change is promoted in this phase.

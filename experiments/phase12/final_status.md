# Phase 12 final status

Дата snapshot: 2026-09-05. Это product-side integration and research snapshot.
Числа `Predicted CHDD` получены через `OfficialChddAdapter`; они не являются
physical CHDD и не являются submission NPV.

## A–J. Starting state and model packages

- Starting HEAD: `52bd158 docs: close CHDD parity audit evidence gaps`.
- No push was performed. Phase 12 commits remain local; remote `main` is untouched.
- Local Phase 12 runtime and evidence commits are `1e9bd39` and `1120b66`;
  the status snapshot was finalized in subsequent local docs commits.
- Package A archive: `wellst-v1-6d2320a08a0a_companion_20260905.zip`, SHA256
  `4ae4a650898dc910dd4be615f079cf037a91cb0f7f42c09f160fa28ac7950c69`.
- Package B archive: `model_z_aggressive_vnext_ensemble_20260905.zip`, SHA256
  `7324afd967dcc3ae252969afbc62bdc07c45ebe6bacd356a1139a8c4f1a2473f`.
- Both packages passed manifest, checkpoint, schema, inventory, executable and
  secret checks. Package A's machine-readable metrics are authoritative where
  its README disagrees.
- `ec95` remains available as `wellst-v1-ec95df7f7c95`, prediction mode
  `absolute`, and rollback/reference.
- `6d232` is integrated as `baseline_response`; all aggressive members are
  integrated as the same `baseline_response` family.

## F–J. Runtime acceptance

`baseline_response` uses the package baseline controls/reference, constructs the
declared baseline/candidate control features, decodes the response and adds it
to the baseline before the normal role projection. The provider then exposes
only domain `Trajectory` objects. No ML framework types cross the provider
boundary.

The challenger passed 103 wells × 224 months, finite/schema/units/provenance
validation and intervention sensitivity. The ensemble passed the same provider
contract on all three members and retains member trajectories for diagnostics.
The existing ec95 full-horizon acceptance remains the reference path.

## K–U. Corpus, comparison and ranking

The frozen CandidateSet is `candidate-set-b88b57dfec42af5a`: 18 raw, 18 unique,
16 admitted schedules, seed 42, canonical 103-well/224-month scenario, and
`OfficialChddAdapter` as economic authority. All three models scored exactly
these schedules; comparison uses each model's own baseline and predicted delta.

The historical corpus has 10 records, of which 6 are compatible strict-OPM
replays. They are not independent test data and all six physical deltas are
non-positive. Compact metrics are in `ranking_metrics.json`; the full generated
rows are in `outputs/phase12/research/same_schedule_historical.json`.

| Model | Sign accuracy | FPR | Pairwise | Spearman | Kendall | P@1/P@3/P@5 | H@1/H@3/H@5 |
|---|---:|---:|---:|---:|---:|---|---|
| ec95 | 0.000 | 1.000 | 0.400 | -0.257 | -0.200 | 0/0/0 | no/no/no |
| 6d232 | 1.000 | 0.000 | 0.467 | -0.200 | -0.067 | 0/0/0 | no/no/no |
| aggressive ensemble | 1.000 | 0.000 | 0.400 | -0.143 | -0.200 | 0/0/0 | no/no/no |

All metrics have `sample_count=6`; they support risk screening only, not model
promotion. Ensemble disagreement had correlation `0.437` with absolute error;
high-disagreement MAE was `143.4443` versus `65.1400` for low disagreement. It
is explicitly not calibrated uncertainty.

## V–Y. Frozen wide-16 and search policy

| Model | Baseline | Best | Delta | Selected candidate | Well |
|---|---:|---:|---:|---|---|
| ec95 | 5185.243089 | 5235.051104 | +49.808016 | `...n0002` | 76 |
| 6d232 | 11892.600989 | 11900.768683 | +8.167694 | `...n0010` | 6 |
| aggressive ensemble | 11884.671964 | 11895.251139 | +10.579175 | `...n0010` | 6 |

The old ec95 wide-16 result is reproduced exactly within floating-point
rounding. Width-only probing gives raw/unique/admitted `18/18/2`, `18/18/16`
and `18/18/18` for widths 2/16/32, while the selected well scope remains
`6,76`. The limiting factor is `max_selected_wells=2`, not the discrete width.
No search-policy change is promoted; `SEARCH_IMPROVEMENT_CONFIRMED=false`.

## Z–AB. Committee decision

The tested policies are `EC95_ONLY`, `CONSERVATIVE_ONLY`, `AGGRESSIVE_ONLY`,
`CONSENSUS_POLICY` and `DIVERSIFIED_COMMITTEE`. Recommended surrogate policy:
`CONSENSUS_POLICY/HOLD`. Explorer: `AGGRESSIVE_ONLY/HOLD`. Rollback:
`EC95_ONLY`. The physical schedule incumbent remains the unchanged canonical
strict-OPM baseline, `11773.948156824054 M RUB`.

## AC–AH. Physical and economic gates

`opm_topk_reference.json` contains five explainable, diversified-by-prediction
screening candidates and their hashes. Strict OPM new runs in Phase 12: `0`.
No new physical uplift was confirmed. Existing Official CHDD decomposition is
retained in product run reports; economics was not modified. Predicted and
physical values remain separate, and the official adapter remains the only
economic authority.

## AI–AK. MAS, API and UI

The numerical comparison was MAS OFF. Existing Phase 10 MAS A/B evidence is
retained: MAS is functional, but no beneficial predicted-objective effect was
confirmed, so `MAS_CONFIRMED_BENEFICIAL=false`. The API/UI still expose bounded
MAS controls, provider catalog, model/artifact provenance, predicted CHDD,
physical reference, diagnostics, traces, history and schedule download. The
new provider selection boundary uses approved catalog artifact paths and does
not accept arbitrary filesystem paths.

## AL–AO. Packaging and audits

The Dockerfile is unchanged by Phase 12 and the local Docker daemon is
available. Docker build/API/UI smoke are recorded after the final regression
run. Package artifacts are local ignored inputs; clean-clone reproduction uses
the registry and package audit. Organizer originals and BLIND data were not
modified. Self-audit, five-perspective adversarial review, corrective pass and
final improvement pass are complete; see the corresponding files in this
directory.

## AP–AV. Decision

Local commits are created after the final checks; `PUSHED=false`.
Remaining blocker: organizer-native high-fidelity Model Z/parity and bounded
physical confirmation. The next action is to obtain/verify that evidence, then
run the prepared Top-K manifest under the existing strict-OPM workflow. Do not
promote a surrogate policy or start another broad search before that evidence.

## Machine-readable flags

```text
PACKAGE_6D232_VERIFIED=true
PACKAGE_AGGRESSIVE_VERIFIED=true
EC95_AVAILABLE=true
BASELINE_RESPONSE_VERIFIED=true
AGGRESSIVE_ALL_MEMBERS_ACTIVE=true
6D232_103X224_PASS=true
AGGRESSIVE_103X224_PASS=true
EC95_103X224_PASS=true
FROZEN_CANDIDATESET_READY=true
SAME_SCHEDULE_COMPARISON_DONE=true
HISTORICAL_PHYSICAL_CORPUS_READY=true
RANKING_METRICS_READY=true
COMMITTEE_POLICY_EVALUATED=true
SEARCH_BOTTLENECK_IDENTIFIED=true
SEARCH_IMPROVEMENT_CONFIRMED=false
STRICT_OPM_TOPK_READY=true
STRICT_OPM_NEW_RUNS_COMPLETED=false
PHYSICAL_UPLIFT_CONFIRMED=false
SURROGATE_POLICY_CHAMPION=CONSENSUS_POLICY/HOLD
PHYSICAL_SCHEDULE_INCUMBENT=canonical-strict-opm-baseline
MAS_CONFIRMED_BENEFICIAL=false
OFFICIAL_CHDD_AUTHORITY_PRESERVED=true
PREDICTED_PHYSICAL_SEPARATION_CLEAR=true
ORGANIZER_ORIGINALS_CHANGED=false
BLIND_TOUCHED=false
SELF_AUDIT_PASS1_COMPLETED=true
ADVERSARIAL_REVIEW_COMPLETED=true
SECOND_CORRECTIVE_PASS_COMPLETED=true
FINAL_IMPROVEMENT_PASS_COMPLETED=true
TESTS_PASS=true (163 passed)
DOCKER_PASS=true (build plus container API/UI smoke)
WORKTREE_CLEAN=true
PUSHED=false
READY_FOR_SUBMISSION_FREEZE=false
```

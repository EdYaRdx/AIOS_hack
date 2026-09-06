# Phase 16 final pre-production review

Snapshot date: 2026-09-06

This is the final pre-production audit of the current repository. It does not
promote a surrogate, change optimizer defaults, modify organizer originals, or
push a branch. The machine-readable claim contract is in
`experiments/phase16/final_claim_manifest.json`; the requirements matrix is in
`docs/phase16_requirements_matrix.md`.

## Starting state

- HEAD: `9f7a24af7e812da5a2a9e7e6bbbab00625021503`
- Branch: `main`, one commit ahead of `gitlab/main`; `PUSHED=false`.
- The worktree is intentionally dirty: Phase 15 UI changes and the user's
  untracked `aeec126_stat.txt`, `cb384be_stat.txt`, and `phase13.diff` remain.
- `external/organizer/` and `BLIND` were not touched.
- `build/`, `outputs/`, `artifacts/`, `.env` and caches are ignored. Artifacts
  and generated reports are local inputs/evidence, not release source.

## Product path audit

The verified software path is:

```text
Experiment UI/API or CLI
  -> OptimizationScenario
  -> optional MAS and SearchPlanCompiler
  -> sparse hierarchical optimizer
  -> CandidateEvaluator / ConstraintEngine
  -> TrajectoryProvider and TrajectoryValidator
  -> OfficialChddAdapter
  -> ranking and RunResult
  -> ModelZScheduleWriter
  -> ModelZScheduleParser semantic parse-back
  -> report, history, trace and wells_schedule.inc
```

LLM outputs are typed planning intents. They do not calculate CHDD, create
Candidates, generate trajectories, call CHDD, or write schedules. The final
numeric authority remains the optimizer, provider, constraints and Official
CHDD boundary.

The UI uses a fixed scenario catalog, keeps evaluation budget separate from
search width, exposes run diagnostics, avoids raw exception details, and does
not embed secrets. The canonical catalog entry preserves the original relative
paths for the baseline schedule, initial state and artifact.

## Canonical deterministic run

Scenario: 103 wells, 224 optimization months, 224 evaluation months, initial
state `2007-01-01`, `team_surrogate`, artifact
`wellst-v1-ec95df7f7c95`, seed 42, normal profile, benchmark-narrow search
policy (evaluation budget 2, discrete width 2, max selected wells 1, beam 1,
one iteration).

| Run | Baseline predicted CHDD | Best predicted CHDD | Delta | Candidate | Logical schedule hash |
|---|---:|---:|---:|---|---|
| 1 | 5185.243088568884 | 5233.225587624789 | 47.982499055905464 | `baseline-real-initial-state-v1-seed-n0001` | `cd39238ad434c4bf62bf27a363f4099028260eeb58d2de3ef120aefaefba8bbd` |
| 2 | 5185.243088568884 | 5233.225587624789 | 47.982499055905464 | `baseline-real-initial-state-v1-seed-n0001` | `cd39238ad434c4bf62bf27a363f4099028260eeb58d2de3ef120aefaefba8bbd` |

The schedule byte hash was also identical in both runs:
`c12d817f712c23e49a3e29b8ad9d86eb54b76df595fc170926cdb1f21c6ebf16`.
Parse-back passed for the supported subset with status
`SUPPORTED_SUBSET_PARSED_NOT_PHYSICALLY_REPLAYED`. This is reproducibility of
the predicted product path, not a high-fidelity simulator result.

## Physical evidence and claim boundary

Phase 14 recorded four successful replays in a pinned local strict-OPM
compatibility lane. The research incumbent is H14-001, injector well 6 at rate
200: `11918.286708230084` M RUB versus physical baseline
`11773.948156824054` M RUB, delta `+144.3385514060301` M RUB and uplift
`+1.2259146166052466%`. The replay used the pinned OPM image
`openporousmedia/opmreleases@sha256:18c497f6a918c160cd290081d4163abf6e2c349797e18e3b5669c9095044adff`.

This is `provisional_strict_opm` evidence only. Phase 16 did not rerun the
15-minute physical job. More importantly, the current `optimize_scenario`
product path has no strict-OPM `TrajectoryProvider`; physical replay is a
separate `replay-opm` CLI lane. Therefore the requirement to reproduce H14-001
from the product path is **BLOCKED**, and no product-path physical uplift or
submission NPV claim is made.

The claim contract separates four surfaces:

1. predicted best: allowed only for the selected provider trajectory and
   Official CHDD calculation;
2. provisional strict-OPM best: allowed only for the recorded compatibility
   replay lane;
3. organizer reference: the recorded physical baseline;
4. submission claim: not allowed until organizer-native fidelity, parity,
   validation and protected-label gates are closed.

## Skeptical and adversarial review

- **Search policy:** width 2 is the conservative current policy. Width 16 was
  evidence-producing, but no global search policy was promoted. The optimizer
  remains bounded and deterministic.
- **MAS:** the path is functional and changes planning inputs in recorded
  experiments. Confirmed objective benefit is false; agents are not allowed to
  override numerical authority.
- **Surrogate:** the current artifact is a provisional pretrain. The policy is
  `HOLD`; predicted uplift is not physical uplift.
- **Economics:** all product scores pass through Official CHDD. Physical and
  predicted baselines are not mixed.
- **Failure handling:** scenario allow-list, safe run IDs, malformed request
  rejection, redacted API errors, artifact/hash validation, NaN checks,
  trajectory validation and OPM failure records are covered by the regression
  suite.
- **Portability:** no developer absolute paths are part of public provider
  payloads. The canonical scenario keeps repository-relative dependencies.
  Docker includes the scenario, initial state, organizer inputs and Python
  dependencies; ignored surrogate weights still require a read-only local
  mount for a team-surrogate run.
- **UI:** the product flow has independent readiness gates, result evidence
  separation, changed-well and economic tables, trace, diagnostics, history,
  errors and download. The supplied Figma canvas was empty, so
  `FIGMA_ALIGNED=false` remains honest.

## Failure-injection coverage

Existing tests cover missing/corrupt surrogate artifacts, invalid checkpoint
content, NaN data, trajectory and constraint rejection, CHDD gate ordering,
OPM capability/flow failure, invalid scenario paths, redacted API failures,
malformed API requests and unsafe run IDs. Phase 16 adds explicit API contract
regressions for unknown runs, unknown scenarios and forbidden request fields.
Read-only output and unavailable CUDA are environment-specific checks; they
are fail-closed runtime conditions and are documented rather than simulated by
mutating the host environment.

## Final review flags

```text
ENGINEERING_READY=true
MODEL_RUNTIME_READY=true
SEARCH_READY=true
PHYSICAL_EVIDENCE_READY=false
OFFICIAL_CHDD_AUTHORITY_PRESERVED=true
PHYSICAL_UPLIFT_CONFIRMED=true  # provisional strict-OPM lane only
FINAL_SEARCH_POLICY=benchmark_narrow width=2 max_selected_wells=1 beam=1 iterations=1
FINAL_SURROGATE_POLICY=HOLD wellst-v1-ec95df7f7c95 provisional_pretrain
PHYSICAL_SCHEDULE_INCUMBENT=H14-001-consensus-injector-6-rate-200
MAS_FUNCTIONAL=true
MAS_CONFIRMED_BENEFICIAL=false
API_READY=true
UI_READY=true
FIGMA_REVIEWED=true
DOCKER_READY=true
PORTABILITY_READY=true
SECURITY_READY=true
REPRODUCIBILITY_READY=true
REQUIREMENTS_MATRIX_COMPLETE=true
FINAL_SCHEDULE_REPRODUCIBLE=true
ORGANIZER_ORIGINALS_CHANGED=false
BLIND_TOUCHED=false
SELF_REVIEW_COMPLETED=true
ADVERSARIAL_REVIEW_COMPLETED=true
CORRECTIVE_PASS1_COMPLETED=true
SECOND_FULL_REVIEW_COMPLETED=true
CORRECTIVE_PASS2_COMPLETED=true
TESTS_PASS=true
WORKTREE_CLEAN=false
PUSHED=false
PREPRODUCTION_READY=true
SUBMISSION_FREEZE_READY=false
SUBMISSION_READY_NOW=false
```

`PHYSICAL_UPLIFT_CONFIRMED=true` is deliberately qualified: it means confirmed
within the Phase 14 provisional strict-OPM lane, not organizer-native Model Z
high fidelity. The remaining blockers are external validation/fidelity gates,
not a hidden green submission state.

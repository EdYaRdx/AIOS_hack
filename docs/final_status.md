# Project status

Overall: **COMPLETE WITH EXTERNAL BLOCKERS**

CORE_INTEGRATION_READY: **true** for Phase 1 offline provider/scenario integration.

SPARSE_HIERARCHICAL_OPTIMIZER_READY: **true** for Phase 2 offline evidence-based sparse search.

Submission/high-fidelity Model Z readiness remains **false**.

The project-owned architecture and an explicit synthetic/mock end-to-end path are implemented and tested. A final organizer-valid schedule and confirmed Model Z NPV cannot be produced honestly without a verified high-fidelity simulator path, complete validation limits, and Model Z trajectory labels.

## Implemented

- Python 3.11/3.12 package with reproducible `pyproject.toml` and project-local environment support.
- Canonical immutable domain contracts for state, schedules, trajectories, candidates, provenance, constraints, risk, and MAS messages.
- Read-only Model Z schedule parser and conservative schedule writer.
- Deterministic well kNN graph, regional mapping, and optional graph feature augmentation.
- Official organizer CHDD adapter, including delegation to official workbook/CSV and norms loaders.
- Configuration-driven constraints with hard reject, visible repair, warning, and unknown/unconfigured states.
- Trajectory provider protocol, explicit blocked Model Z truth engine, and deterministic synthetic/mock provider.
- Frozen Phase 1 `TrajectoryProvider` contract with typed provider failures and required metadata.
- Deterministic `KnownStubTrajectoryProvider` for exact predefined offline integration tests.
- `OptimizationScenario`, JSON scenario loading, provider factory, and `aios-track2 optimize --scenario`.
- Compact and graph-conditioned ridge trajectory ensemble interfaces with chronological splitting, per-target metrics, uncertainty, OOD, and NaN protection.
- Risk-aware `CandidateEvaluation` with provenance, CHDD, repair, margins, disagreement, OOD, trust distance, and penalties.
- Evidence-based sparse hierarchical beam search with stable schedule/evaluator cache, plateau events, regional allocation, selected-well refinements, budget diagnostics, and seeded bounded Differential Evolution refinement support.
- Active-learning selection/labeling interface with fail-closed real labeling and explicit mock mode.
- Five-role tool-driven MAS, offline deterministic coordinator, separate prompts, and optional typed LLM reasoning boundary.
- CLI commands for status, Model Z inspection, synthetic demo, and local web UI.
- CLI scenario optimization command for Phase 1 known-stub/synthetic offline runs.
- Provisional schedule/report export with explicit synthetic provenance.
- Dockerfile and `.dockerignore` for local UI packaging.

## Verified

- Project-owned test suite: **46 passed** in the latest release-preparation run (`2.17s`).
- Dependency integrity: `pip check` reported no broken requirements.
- Source/tests/experiment compilation: completed successfully.
- Official CHDD regression subset: **9 passed, 2 skipped**.
- Model Z schedule read-only inspection: 103 declared wells, 370 dated steps, 21,978 producer control rows, 9,352 injector control rows, 1994-11-01 through 2025-08-01.
- CLI `status`, `inspect-model-z`, and `demo` executed successfully.
- CLI `optimize --scenario configs\phase1.known_stub.json` executed successfully for the Phase 1 offline integration harness.
- CLI `optimize --scenario configs\phase1.known_stub.json` selected `phase1-known-stub-seed-n0003`, generated schedule/report/manifest artifacts, and passed supported-subset parse-back validation.
- CLI `demo` executed successfully with the explicit `SYNTHETIC/MOCK` status and `high_fidelity_verified=false`.
- Optimizer diagnostics are written into scenario run reports and cover generated candidates, cache hits, provider-bound evaluations, scored/rejected candidates, search events, refinements, and budget exhaustion.
- Local HTTP `/api/status` endpoint exercised by integration test.
- Organizer archive hashes remain:
  - Model Z: `4AF3B60F8C053B858D52882BC514F2CDF434573C3919574E532E620D06C45AAA`
  - CHDD: `520ADD4263D5928FB5676D2D2F5CF90DCC9A4DAF4CDA89B28F587B1017A7D2A6`

Not verified:

- Docker image build, because the local Docker daemon was unavailable.
- Official cross-language CHDD parity, because the corrected JavaScript core is absent.
- Official CHDD input-selection CLI test, because the supplied extracted filename encoding does not match its test reference.
- Any Model Z simulator run or surrogate accuracy claim.

## Experiments

`EXP-001` is **SYNTHETIC/MOCK**. It validates chronological training/evaluation, compact and graph-conditioned ensemble interfaces, uncertainty/OOD, hierarchical optimization, constraints, official CHDD integration, and candidate ranking.

The graph-conditioned model performed better on the synthetic target because neighbor signal was deliberately included in that target. This is not evidence that graph conditioning improves Model Z. Both held-out chronological segments were flagged OOD, demonstrating visible distribution shift.

Exact configuration and result:

- `experiments/configs/exp_001.json`
- `experiments/results/EXP-001/result.json`

## Surrogate status

Implemented model: seeded bootstrap ridge trajectory ensemble with compact or optional graph-conditioned features.

Available data: the official CHDD package contains a 50-row instructional workbook with synthetic well names and a blank template. It is suitable for CHDD regression only, not Model Z surrogate training.

Model Z training status: **BLOCKED** by missing verified trajectory labels. There are no supported Model Z MAE/RMSE, rollout, stability, uncertainty-calibration, or inference-quality claims.

## Optimization status

Implemented:

- baseline-relative sparse STOP and optional conversion candidates;
- plateau-window rate changes;
- regional allocation;
- selected-well bounded corrections;
- stable schedule/evaluator cache;
- deterministic evaluation budget accounting and diagnostics;
- optional bounded Differential Evolution refinement over selected wells;
- deterministic beam search;
- hard-constraint gating and visible repairs;
- risk penalties for disagreement, OOD, and trust distance.

The optimizer works in project tests and synthetic/offline integration, but solution quality is unverified on Model Z. Research-derived values such as monthly chronology, 98.69% zero same-mode changes, historical producer/injector ranges, and sparse conversions are search priors, not hard constraints.

## MAS status

Implemented roles:

- Field Coordinator;
- Production Planning Agent;
- Injection/PPD Planning Agent;
- Constraint/Safety Agent;
- Economics/Verification Agent.

Offline deterministic mode is fully tested and needs no external credentials. The optional typed LLM boundary may select tool actions only; it cannot carry well rates or remove numerical optimization/economic verification. No live external LLM provider was configured or tested.

## Simulator status

**BLOCKED / UNVERIFIED.** No unchanged-Model-Z authoritative simulator execution exists in the repository. OPM Flow remains non-authoritative under ADR 0005 because `PINCHREG` compatibility/execution has not been demonstrated.

The real provider fails closed with `BLK-001`. The synthetic provider is explicitly non-authoritative.

## CHDD status

The project dynamically loads the official organizer Python implementation (`7.0.2-negative-row-filter`) and official loaders. Project code does not duplicate or modify CHDD formulas.

Official methodology tests passed. Two optional JS parity tests were skipped, and the input-selection test is blocked by supplied filename encoding. These limitations are recorded in `docs/blockers.md`.

## Final schedule status

No organizer-validation-ready `wells_schedule.inc` exists.

The runnable demo produces:

`outputs/schedules/provisional_synthetic_wells_schedule.inc`

The Phase 1 scenario harness can produce:

`outputs/runs/phase1-known-stub-run/wells_schedule.inc`

Status: **predicted/synthetic, provisional, not simulator-verified, not organizer-validation-ready**.

## NPV status

- Synthetic demo CHDD/NPV-like result: `33.00954902860316` million RUB in the latest run, calculated by official CHDD over a synthetic/mock trajectory.
- Predicted Model Z NPV: unavailable.
- High-fidelity verified Model Z NPV: unavailable.

The synthetic value is interface evidence only and must not be submitted as Model Z NPV.

## Remaining blockers

### P0

- `BLK-001`: no verified unchanged-Model-Z high-fidelity simulator.
- `BLK-005`: no verified Model Z trajectory labels for surrogate training/evaluation.

### P1

- `BLK-002`: incomplete machine-readable organizer validation constraints, including unknown injection/ramp limits.

### P2

- `BLK-004`: official CHDD CLI filename encoding mismatch in extracted organizer package.
- `BLK-006`: Docker daemon unavailable for image validation.

## How to run

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\aios-track2.exe status
.\.venv\Scripts\aios-track2.exe inspect-model-z
.\.venv\Scripts\aios-track2.exe demo
.\.venv\Scripts\aios-track2.exe serve --host 127.0.0.1 --port 8000
.\.venv\Scripts\aios-track2.exe optimize --scenario configs\phase1.known_stub.json
```

Reproduce the synthetic experiment:

```powershell
.\.venv\Scripts\python.exe experiments\exp_001_synthetic_smoke.py
```

Docker, when its daemon is available:

```powershell
docker build -t aios-track2 .
docker run --rm -p 8000:8000 aios-track2
```

## Submission readiness

Ready:

- reproducible project source and tests;
- documented architecture and data contracts;
- official CHDD adapter and regression coverage;
- Model Z schedule inspection;
- constraints, optimization, risk, active-learning boundary, MAS, CLI, and minimal UI;
- explicit demo and container recipe.

Not ready:

- trained/validated Model Z surrogate;
- authoritative Model Z truth execution;
- complete organizer validation configuration;
- simulator-verified final schedule;
- confirmed submission NPV.

These gaps require organizer/infrastructure evidence and cannot be filled without fabricating results or altering source-of-truth material.

## Repository release status

- `PRIVATE_TEAM_GITLAB_READY = true` for the technical repository preparation, subject to human confirmation that private storage of organizer-provided materials is permitted by the hackathon terms.
- `PUBLIC_SAFE_GITLAB_READY = false` because organizer redistribution permission and a private bootstrap/mount path for the official assets are unresolved.
- Internal review, research, and prompt notes live under `docs/internal/`; canonical project documentation remains directly under `docs/`.
- Extracted CHDD `input/` and `output/` artifacts are no longer tracked. Organizer originals under `docs/organizer/` and `external/organizer/` were not edited or deleted.
- The existing GitHub `origin` and repository history were left unchanged. No GitLab push, remote addition, commit, tag, or history rewrite was performed.

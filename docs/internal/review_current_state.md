# Current State Review

Review date: 2026-08-27

Scope: repository reconstruction, environment audit, runtime verification, and critical review before any major implementation changes.

## Evidence Labels

- ORGANIZER FACT: organizer-supplied material or immutable external original.
- SOURCE-CODE FACT: directly observed in repository code.
- EXPERIMENTALLY VERIFIED: reproduced on this machine during this review.
- ARCHITECTURAL DECISION: Accepted ADR or AGENTS.md governance.
- ASSUMPTION: plausible but not verified.
- UNKNOWN: not determined from available evidence.
- BLOCKED: cannot proceed honestly without external evidence or infrastructure.

## Governance Checked

ARCHITECTURAL DECISION: `AGENTS.md` requires Accepted ADR review before changing system architecture, simulator truth, CHDD behavior, optimization strategy, action space, surrogate interfaces, or MAS boundaries.

ARCHITECTURAL DECISION: Accepted ADRs present:

- `docs/decisions/0001-use-official-chdd.md`
- `docs/decisions/0002-no-marl-critical-path.md`
- `docs/decisions/0003-hierarchical-action-space.md`
- `docs/decisions/0004-surrogate-predicts-trajectories.md`
- `docs/decisions/0005-opm-flow-not-truth-engine-yet.md`

Key constraints from ADRs:

- Use official organizer CHDD as economic authority.
- Keep MARL out of the critical numerical path.
- Use hierarchical mixed-variable action space by default.
- Surrogate predicts trajectories, not authoritative NPV.
- Do not treat OPM Flow as Model Z truth until unchanged-deck execution is verified.

## Verified Project Tree

SOURCE-CODE FACT: project-owned tree contains:

- `src/aios_track2/domain/`: typed domain contracts.
- `src/aios_track2/data/`: Model Z schedule parser/writer.
- `src/aios_track2/constraints/`: config-driven constraint engine.
- `src/aios_track2/economics/`: official CHDD adapter.
- `src/aios_track2/simulator/`: trajectory provider protocol, synthetic provider, blocked Model Z truth engine, active learning.
- `src/aios_track2/surrogate/`: ridge ensemble provider, dataset split, OOD, metrics.
- `src/aios_track2/optimization/`: evaluator, beam search, hierarchical candidate generation, Differential Evolution utility.
- `src/aios_track2/mas/`: schemas, tools, offline coordinator, optional typed LLM wrapper, prompt stubs.
- `src/aios_track2/api/`: local stdlib HTTP UI/API.
- `configs/`: default and synthetic demo configs.
- `experiments/`: EXP-001 synthetic smoke.
- `tests/`: 12 project test files.
- `external/organizer/`: immutable Model Z and CHDD originals.

Phase 1 update: `build/` and `src/aios_track2.egg-info/` generated package artifacts were removed from source control after this review identified editable-source ambiguity. `src/aios_track2` is now the documented source of truth.

## Environment Audit

EXPERIMENTALLY VERIFIED:

- OS: Windows NT 10.0.26200.0.
- PowerShell: 5.1.26100.9168.
- System Python: 3.11.0.
- `.venv` Python: 3.11.0.
- `pip`: 26.2.1 from `.venv`.
- Package install: `aios-track2 0.1.0` installed editable from `C:\Projects\GitHub\AIOS_hack`.
- CLI exists: `.venv\Scripts\aios-track2.exe`.
- `pip check`: no broken requirements.
- Docker CLI: 29.4.3.
- Docker daemon: unavailable, Docker Desktop Linux engine pipe missing.
- Git branch: `main`.
- Git HEAD: `a6aca62ba07f61beeb883c3ed5dba1c189d6236c`.
- Git status before review docs: dirty files included `src/aios_track2.egg-info/*`; after running EXP-001, `experiments/results/EXP-001/result.json` was also modified by generated experiment output.

Machine-specific paths found:

- Documentation intentionally contains local Windows command examples using `.venv`.
- Runtime output and CLI JSON include absolute current paths such as `C:\Projects\GitHub\AIOS_hack\...`.
- No hard-coded old user directory was found in project-owned source outside documented run commands and generated/status output.

## Verification Results

EXPERIMENTALLY VERIFIED:

| Check | Result |
|---|---|
| Project test suite | `32 passed in 2.32s` |
| Compile smoke | `python -m compileall -q src tests experiments` succeeded |
| `pip check` | no broken requirements |
| Official CHDD subset | `9 passed, 2 skipped in 0.34s` |
| Official CHDD input-selection test | collection error, missing mojibake CLI filename |
| CLI `status` | succeeded, reports official CHDD available and BLK-001 |
| CLI `inspect-model-z` | succeeded |
| CLI `demo` | succeeded, synthetic/mock only |
| EXP-001 | succeeded, synthetic/mock only |
| HTTP `/api/status` | succeeded on `127.0.0.1:8765` |
| HTTP `/` | returned 200 |
| Docker build/run | not verified, daemon unavailable |

Model Z inspection reproduced:

- wells: 103
- schedule steps: 370
- producer control rows: 21,978
- injector control rows: 9,352
- first date: 1994-11-01
- last date: 2025-08-01

## Working Components

READY or PARTIALLY READY components:

- Domain invariants reject duplicate dates, duplicate well states, invalid shut rates, negative/NaN-like quantities.
- Model Z parser reads supported schedule control subset from immutable original.
- Model Z writer emits a conservative include format and provenance comments.
- Official CHDD adapter dynamically loads organizer `chdd_model.py` and delegates workbook/norm loading to organizer code.
- Constraint engine can hard reject, repair, and mark unknown/unconfigured validation gaps.
- CandidateEvaluator centralizes constraint -> provider -> CHDD -> risk scoring.
- SyntheticDeclineProvider is deterministic and explicit mock.
- UnavailableModelZTruthEngine fails closed under BLK-001.
- EnsembleTrajectoryProvider gives a stable predicted trajectory provider path for fitted ridge ensemble.
- BeamSearchOptimizer and HierarchicalCandidateGenerator work in tests/demo.
- DifferentialEvolution is tested as a deterministic utility.
- OfflineFieldCoordinator creates auditable tool traces and uses deterministic tools.
- API/CLI status/demo paths run locally.

## Partially Working Components

- Constraints: organizer-known producer limit is configured, but injection and ramp limits are unknown/unconfigured by default.
- Optimization: hierarchy exists but is minimal and synthetic-validated only; DE is not integrated into a scenario command or regional continuous subproblem.
- Risk: diagnostics are present, but default penalties in `configs/default.json` are zero until calibrated.
- MAS: five roles exist in schemas/traces/prompts, but only coordinator, constraint/safety, and economics/verification perform real tool-backed behavior today.
- UI/API: useful local smoke surface, not a complete hackathon workflow UI.
- Surrogate: interface and baseline provider exist, but no Model Z-trained provider/checkpoint exists.
- Active learning: selection and labeler exist, but real labeling is blocked without authoritative simulator.

## Stubs and Placeholders

- `SyntheticDeclineProvider`: explicit mock, useful for tests and demos only.
- `UnavailableModelZTruthEngine`: intentional fail-closed truth-engine placeholder.
- Production Planning Agent: currently emits trace intent only; no production analytics.
- Injection/PPD Planning Agent: currently emits trace intent only; no pressure/injection analytics.
- Prompt files: very short guardrail prompts, not full production prompt contracts.
- LLM integration: only a `StructuredReasoner` protocol/wrapper exists; no concrete API client.
- `optimize --scenario`: not implemented.
- `OptimizationScenario`: not found as a runtime object.

## Blockers

- BLOCKED: BLK-001, no verified unchanged-Model-Z high-fidelity simulator path.
- BLOCKED: BLK-005, no verified Model Z trajectory labels.
- BLOCKED/PARTIAL: BLK-002, complete organizer validation constraints are unavailable as machine-readable config.
- CONTAINED: BLK-004, official CHDD input-selection test references a filename not present under the extracted mojibake names.
- LOCAL: BLK-006, Docker daemon unavailable.

## Stale or Risky Documentation

- `docs/progress.md` says an earlier environment used Python 3.12.10 and Git was unavailable. Current machine uses Python 3.11.0 and Git is available.
- Previous test results remain accurate after reproduction for project tests and CHDD subset, but should now be considered updated by this review.
- Documentation is mostly honest about synthetic/mock status and blockers.
- Some files display mojibake for Russian text in this shell output; this appears to be encoding display/extraction related, not reviewed as a semantic documentation failure.

## Bottom Line

EXPERIMENTALLY VERIFIED: the repository is runnable on this machine for the project-owned synthetic/mock path, official CHDD adapter, tests, CLI, EXP-001, and local API status.

BLOCKED: it is not capable of producing a verified Model Z schedule or confirmed Model Z NPV because the trained surrogate, labels, authoritative simulator, and full validation constraints are absent.

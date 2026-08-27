# Prioritized Next Steps

Review date: 2026-08-27

Principle: maximize integration reliability, reproducibility, architecture clarity, hackathon usefulness, and testability with minimal complexity.

## P0 - Must Fix Before Teammate Surrogate Integration

1. Freeze the `TrajectoryProvider` contract.
   - Define required variables, units, metadata keys, provider status, and typed errors.
   - Add provider conformance tests.

2. Add a deterministic `KnownStubTrajectoryProvider`.
   - Return explicit known trajectories.
   - Never claim reservoir physics.
   - Include metadata/provenance fixtures.

3. Add an offline E2E acceptance test.
   - Scenario -> MAS -> optimizer -> constraints -> stub provider -> official CHDD -> writer -> parse-back.
   - Assert hard reject happens before provider call.
   - Assert known best candidate is selected.

4. Introduce `OptimizationScenario`.
   - Include initial state, schedule, constraints, horizon, provider config, optimizer config, risk config, objective, provenance.

5. Add `aios-track2 optimize --scenario <config>` in stub/synthetic mode.
   - Do not connect real LLM or real surrogate yet.
   - Produce a run report and provisional schedule with clear provenance.

## P1 - Needed for Stable Competition Runtime

1. Add provider selection config.
   - `stub`, `synthetic`, `surrogate`, `model_z_truth_unavailable`.
   - Keep fail-closed behavior for unavailable truth.

2. Add evaluation cache and candidate deduplication.
   - Stable schedule hash.
   - Budget reporting.
   - Early stopping.

3. Integrate Differential Evolution as a lower-level continuous optimizer.
   - Use only through `CandidateEvaluator`.
   - Keep constraints and CHDD in the loop.

4. Expand constraint source labeling.
   - Organizer fact vs project default vs synthetic demo vs unknown.
   - Make validation profile reportable through API/CLI.

5. Expand MAS from trace-only roles to structured agent outputs.
   - Production search intent.
   - Injection/PPD search intent.
   - Constraint/safety report.
   - Economics/provenance report.
   - Field coordinator decision.

6. Add Polza-ready `LlmClient` abstraction, but keep offline default.
   - `OfflineDeterministicLlmClient`.
   - `PolzaLlmClient` behind optional dependency/config.
   - JSON schema validation and secret redaction.

## P2 - Useful Improvements

1. Add richer API/UI for scenario runs.
   - Run status, selected candidate, alternatives, traces, constraints, artifacts.

2. Add provider batch prediction.
   - Useful for optimizer speed once real surrogate arrives.

3. Add typed risk calibration config.
   - Keep default penalties honest until verified experiments exist.

4. Improve schedule writer validation.
   - Lint generated include subset.
   - Parse generated output again as part of each run report.

5. Add artifact manifest.
   - Schedule, report, config snapshot, code commit, provider version, prompt versions.

## P3 - Optional / Research Ideas

1. Compare graph-conditioned and compact surrogate only after leakage-safe Model Z labels exist.

2. Evaluate alternative optimizers after scenario acceptance exists.
   - CMA-ES, larger DE, Bayesian optimization, or hybrid search.

3. Explore MARL only after a cheap validated environment and transfer benchmark exist.

4. Add richer LLM explanations for UI demos after deterministic runtime is stable.

## Smallest High-Leverage Implementation Phase

Recommended next implementation phase:

```text
TrajectoryProvider contract docs/tests
    + KnownStubTrajectoryProvider
    + OptimizationScenario dataclass/config loader
    + offline E2E acceptance test
    + optimize --scenario in stub mode
```

Why this phase:

- It creates the exact connection point for the teammate model.
- It proves the system can run without network or real surrogate.
- It does not change official CHDD, organizer originals, or ADR boundaries.
- It turns the current demo skeleton into an integration harness.

## Technical Lead Execution Sequence

1. Freeze provider output schema and metadata.
2. Add conformance tests with a stub provider.
3. Add scenario object and config loader.
4. Add offline acceptance test.
5. Add `optimize --scenario` with stub provider.
6. Wire synthetic provider as a non-authoritative scenario option.
7. Add artifact manifest and parse-back validation.
8. Add teammate surrogate adapter behind config.
9. Run provider conformance tests against teammate artifact.
10. Run scenario smoke with teammate provider and synthetic-safe constraints.
11. Add risk penalty calibration only from verified validation experiments.
12. Improve MAS role outputs and optional Polza client after deterministic path is stable.

## Recommended Next Codex Implementation Prompt

```text
Implement the smallest integration-readiness phase only.

Before edits, read AGENTS.md and Accepted ADRs. Do not alter organizer originals,
official CHDD formulas, optimizer architecture, or MAS numerical authority.

Add:
1. A formal provider contract document or module comments defining required
   TrajectoryProvider outputs and metadata.
2. KnownStubTrajectoryProvider for deterministic offline acceptance tests.
3. OptimizationScenario dataclass plus JSON loader.
4. `aios-track2 optimize --scenario <config>` that supports stub/synthetic
   providers only and writes a provenance-clear report and schedule.
5. One E2E acceptance test proving scenario -> MAS -> optimizer -> constraints
   -> stub provider -> official CHDD -> writer -> parse-back.

Keep all new outputs explicitly non-authoritative unless provenance is verified
high fidelity. Run the full project test suite and report results.
```

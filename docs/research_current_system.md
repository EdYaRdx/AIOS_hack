# Research: Current System

Review date: 2026-08-27

This report reconstructs what the system is today and what problem it can honestly solve now. It is not a target implementation.

## Evidence Base

SOURCE-CODE FACT:

- Runtime source is under `src/aios_track2`.
- `build/lib/aios_track2` is also tracked in Git and mirrors built package output.
- CLI command comes from `pyproject.toml`: `aios-track2 = aios_track2.cli:main`.
- Current commands are `status`, `inspect-model-z`, `demo`, and `serve`.
- There is no `optimize --scenario` command.

Phase 1 update: generated `build/` and `*.egg-info/` artifacts were removed from source control, both are ignored, and `aios-track2 optimize --scenario` now exists for known-stub/synthetic offline integration scenarios.

EXPERIMENTAL RESULT:

- Project tests: `32 passed in 2.12s`.
- Official CHDD subset: previously reproduced as `9 passed, 2 skipped`.
- `aios-track2 inspect-model-z` reproduced 103 wells, 370 supported schedule steps, 21,978 producer rows, 9,352 injector rows.
- `experiments/research_model_z_analysis.py` generated `outputs/analysis/research_model_z_analysis.json`.

ARCHITECTURAL DECISION:

- Official CHDD stays authoritative.
- MARL is not in the critical numerical path.
- The action space should be hierarchical.
- The surrogate predicts trajectories, not final authoritative NPV.
- OPM Flow is not authoritative until unchanged Model Z execution is verified.

## What System Exists Today

The current system is a deterministic, provenance-aware integration skeleton:

```text
typed candidate schedule
    -> deterministic constraint repair/check
    -> trajectory provider
    -> official CHDD adapter
    -> candidate evaluation
    -> small hierarchical beam search
    -> offline MAS tool traces
    -> synthetic demo report/schedule
```

It is strongest as an integration harness and weakest as a production optimizer.

## Numerical Core

SOURCE-CODE FACT:

- `CandidateEvaluator` is the numerical center.
- It calls `ConstraintEngine.evaluate_and_repair` first.
- Hard rejects return `EvaluationStatus.REJECTED` before provider invocation.
- Feasible/repaired schedules go to `TrajectoryProvider.predict`.
- `OfficialChddAdapter.records_from_trajectory` maps trajectory monthly quantities to official CHDD records.
- `OfficialChddAdapter.evaluate` delegates to organizer `chdd_model.compute_calculation`.
- Risk-adjusted score is `total_chdd_m - configured penalties`.

Observation:

- This boundary is good and should be preserved.
- It keeps constraint feasibility, physical prediction, economic scoring, and risk labeling separate.

Implication:

- The teammate surrogate can be integrated if it implements the provider contract.
- Optimizer and MAS should continue to depend on `CandidateEvaluator`, not on ML model classes.

Recommendation:

- Freeze `CandidateEvaluator` as the scoring boundary.
- Add typed provider errors, provider conformance tests, batch evaluation support, and schedule hashes around it.

Confidence / missing evidence:

- High confidence on boundary shape from source and tests.
- Missing evidence: real surrogate latency, uncertainty quality, and Model Z validation behavior.

## What It Can Solve Today

EXPERIMENTAL RESULT:

Today the repository can solve deterministic synthetic/mock integration problems:

- inspect immutable Model Z schedule subset;
- run deterministic synthetic trajectory demo;
- score synthetic trajectories through official CHDD;
- run a small beam search over synthetic candidates;
- write a provisional schedule include;
- produce MAS-like typed traces;
- serve a local status/demo page.

It cannot solve the actual competition optimization problem yet.

BLOCKED:

- No verified unchanged-Model-Z simulator path.
- No verified Model Z trajectory labels.
- No trained Model Z surrogate.
- No complete organizer validation constraints.
- No confirmed Model Z NPV.

## Strong Boundaries

Evidence -> Observation -> Implication -> Recommendation:

1. SOURCE-CODE FACT: `TrajectoryProvider` is a small protocol.
   Observation: optimizer/evaluator do not know model architecture.
   Implication: teammate model can be plugged in without core rewrites if the contract is formalized.
   Recommendation: keep provider abstraction and freeze output schema.
   Confidence: high.

2. SOURCE-CODE FACT: CHDD adapter imports official code dynamically.
   Observation: project code does not duplicate formulas.
   Implication: economic drift risk is low.
   Recommendation: preserve adapter-only economics.
   Confidence: high.

3. SOURCE-CODE FACT: constraints run before provider and CHDD.
   Observation: infeasible schedules do not get economic scores.
   Implication: high score cannot bypass hard rejection.
   Recommendation: keep this gate and expand validation profile.
   Confidence: high.

4. SOURCE-CODE FACT: provenance exists on schedules and trajectories.
   Observation: synthetic/mock and predicted values are visibly labeled.
   Implication: safer reporting.
   Recommendation: require provenance in all future scenario artifacts.
   Confidence: high.

## Weak or Missing Boundaries

1. SOURCE-CODE FACT: no `OptimizationScenario`.
   Observation: demo is hard-coded around synthetic setup.
   Implication: there is no stable runtime input object for real runs.
   Recommendation: P0 scenario dataclass/config loader.
   Confidence: high.

2. SOURCE-CODE FACT: risk metadata is a free mapping and default penalties are zero.
   Observation: risk infrastructure exists but is not operationally calibrated.
   Implication: OOD/uncertainty can be logged without affecting selection.
   Recommendation: formalize metadata now, calibrate penalties only after labels.
   Confidence: high.

3. SOURCE-CODE FACT: `build/lib` is tracked.
   Observation: developers can edit generated/built copy by accident; current IDE tab points there.
   Implication: changes may not affect editable runtime source.
   Recommendation: stop treating `build/lib` as a development target; later remove tracked build artifacts or add explicit sync policy.
   Confidence: high.

4. SOURCE-CODE FACT: no evaluation cache or stable schedule hash.
   Observation: beam search can rescore duplicates and cannot report reproducible budget details.
   Implication: scaling to 103 wells will waste provider calls.
   Recommendation: P1 candidate hashing and evaluator cache.
   Confidence: high.

## Premature Abstractions

ENGINEERING INFERENCE:

- The ridge ensemble and graph-conditioned provider are useful baseline scaffolding, but should not define the teammate model interface.
- Active learning is correctly fail-closed, but cannot become useful until an authoritative labeler exists.
- Five MAS roles are acceptable as a competition story, but current code does not justify five fully autonomous agents yet.

Recommendation:

- Keep these modules but prevent them from becoming mandatory architectural dependencies.
- Make scenario/provider/MAS contracts the frozen layer, not any particular baseline model or prompt text.

## Hidden System Issue: Tracked Build Output

SOURCE-CODE FACT:

- `git ls-files build` lists many `build/lib/aios_track2/*` files.
- The active IDE file is `build/lib/aios_track2/optimization/hierarchical.py`.

Observation:

- This is a real developer-experience hazard. Editable install points to the project root/source package, but contributors may modify `build/lib`.

Implication:

- Fixes may appear in IDE but not affect tests/runtime, or source and built copy may diverge.

Recommendation:

- Treat `src/aios_track2` as the only source of truth.
- P1 cleanup: remove tracked `build/lib` if project governance allows, or add a loud document note and CI check preventing divergence.

Phase 1 resolution:

- Tracked `build/lib` and `src/aios_track2.egg-info/` artifacts were removed; `build/` and `*.egg-info/` were added to `.gitignore`.
- `src/aios_track2` is documented as the only editable source tree.

Confidence / missing evidence:

- High confidence that this is a risk.
- Need team decision before removing tracked files.

## Answer: What System Do We Actually Have?

We have a runnable synthetic/mock, official-CHDD-scored, deterministic optimization and MAS trace harness. It is integration-oriented and relatively safe, but it is not yet a Model Z optimizer.

## Answer: What Problem Can It Solve Today?

It can validate code paths and interfaces. It can rank synthetic candidates through official CHDD. It cannot optimize Model Z with physical authority or produce a submission-ready schedule.

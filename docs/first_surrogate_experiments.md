# First Real Surrogate Experiments

This is a planning document only. No real surrogate experiment is run by the
pre-surrogate runtime.

## Entry gate

Start only after the team supplies a real trajectory provider implementing the
project-owned `TrajectoryProvider` contract, verified units, provenance,
model/dataset version, and a reproducible model artifact. The provider must
pass the reusable conformance tests and trajectory validation.

The official organizer CHDD remains the only economic authority. Synthetic and
known-stub results are integration evidence, not Model Z economic claims.

## First matrix

Use one fixed scenario, seed, horizon, CHDD configuration, and evaluation
budget. Compare MAS OFF and MAS ON under `conservative`, `normal`, and `wide`
profiles. Record generated, feasible, evaluated, rejected, selected, and
provider invocation counts, plus provenance, uncertainty/OOD metadata, repairs,
and runtime.

Do not choose a profile from known-stub uplift. Use the same matrix for the
real surrogate and retain every run artifact under `outputs/runs/<run_id>/`.

## Required evidence

- baseline and optimized CHDD from the same `CandidateEvaluator`;
- candidate trajectory validation and provider metadata;
- SearchPlan requested/effective scope and fallback status;
- top candidates and selection rationale;
- constraint repairs and hard rejects;
- schedule writer parse-back in the supported subset;
- explicit `HIGH_FIDELITY_MODEL_Z_VERIFIED=false` until organizer validation.

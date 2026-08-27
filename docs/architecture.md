# Architecture

## Status and principles

The implemented architecture follows Accepted ADRs 0001–0005:

- official CHDD remains the deterministic economic authority;
- MARL is outside the critical path;
- controls use hierarchical mixed-variable candidate generation;
- learned models predict trajectories, not authoritative NPV;
- Model Z high-fidelity execution fails closed until verified.

Every trajectory and economic result carries provenance. Hard constraints are evaluated before trajectory scoring, repair operations remain visible, and a high predicted value cannot bypass rejection.

## Runtime flow

```text
ControlSchedule + FieldState
        |
        v
ConstraintEngine ---- hard reject / visible repairs / unknown limits
        |
        v
TrajectoryProvider
  +-- EnsembleTrajectoryProvider (PREDICTED; compact or graph-conditioned)
  +-- SyntheticDeclineProvider (SYNTHETIC/MOCK; demo/test only)
  +-- UnavailableModelZTruthEngine (fail-closed, BLK-001)
        |
        v
Trajectory + uncertainty + OOD + trust-region distance
        |
        v
OfficialChddAdapter -> organizer `chdd_model.compute_calculation`
        |
        v
CandidateEvaluation -> risk-adjusted score and provenance
        |
        v
Hierarchical beam search / Differential Evolution utility
        |
        v
OfflineFieldCoordinator and structured agent tool traces
        |
        v
Provisional schedule/report export
```

## Components

### Domain

Frozen dataclasses define well modes, state, schedule controls, trajectories, candidates, constraint reports, risk diagnostics, and MAS messages. Constructors reject duplicate keys, unsorted schedules, NaNs, infinities, and invalid shut-well rates.

### Data and graph

`ModelZScheduleParser` reads supported `WELSPECS`, `DATES`, `WCONPROD`, `WCONINJE`, and `WELOPEN` records from the immutable schedule. It verified 103 declared wells and 370 dated control steps in the supplied deck. The writer emits a conservative include subset and explicit provenance comments.

Well coordinates support deterministic k-nearest-neighbor graphs and coarse configurable regions. Neighbor features are optional; graph conditioning is not promoted without Model Z evidence.

### Constraints

Constraint configuration distinguishes hard rejection, repairable violations, warnings, and unknown/unconfigured organizer limits. The official producer liquid-rate ceiling of 500 is configured from the CHDD methodology. Injection and ramp-rate validation values default to unknown rather than invented values.

### Trajectory providers and surrogate

The provider protocol decouples optimization from model architecture. The ridge ensemble is a CPU-friendly baseline with bootstrap disagreement, chronological splits, per-target metrics, standardized-distance OOD, and optional graph features. It is not trained on Model Z because verified labels are unavailable.

The deterministic synthetic provider exists only for interface tests and demos. The Model Z truth provider raises a typed blocker error.

### Economics

`OfficialChddAdapter` dynamically loads organizer `chdd_model.py` and delegates Excel/CSV parsing to organizer `excel_io.py`. No CHDD formulas are duplicated. Explicit monthly trajectory quantities map to official required columns before deterministic evaluation.

### Optimization

Hierarchical candidate generation performs baseline-relative sparse events, regional allocation, plateau-window rate changes, and selected-well bounded corrections. Beam search ranks only scored candidates and uses a stable schedule/evaluator cache so duplicate schedules are not resent to the provider/CHDD path. It reports deterministic search diagnostics: generated and deduplicated candidates, cache hits, rejected candidates, provider-bound evaluations, scored candidates, event counts, regional changes, selected-well refinements, optional continuous refinements, and budget use.

The generic seeded Differential Evolution utility is available as an optional selected-well refinement stage and is disabled by default. The optimizer depends on `CandidateEvaluator`, not a particular neural architecture. Research-derived Model Z facts such as monthly chronology, 98.69% zero same-mode control changes, historical producer/injector ranges, and sparse producer-to-injector conversions are encoded as search priors/trust-region evidence only; they are not validation constraints.

### Active learning

Candidate selection and label orchestration are implemented. Real labeling returns `BLOCKED` until an authoritative provider exists. Synthetic labeling requires explicit `mock_mode=True` and returns `MOCK`, never verified.

### MAS and API

The five roles are Field Coordinator, Production Planning, Injection/PPD Planning, Constraint/Safety, and Economics/Verification. Prompts are separate from schemas. The offline coordinator calls deterministic tools, returns typed summaries, and produces provenance-aware explanations without external credentials. An optional `StructuredReasoner` may select typed tool actions, but its schema has no numerical-control fields and cannot remove optimizer or verification steps.

The local stdlib web server exposes status and the synthetic demo. It is a minimal hackathon interaction surface, not a hardened production service.

## Fallback order

When trained and validated artifacts eventually exist:

```text
graph trajectory ensemble
    -> compact trajectory ensemble
    -> deterministic baseline
```

Fallback selection must remain explicit in output provenance. The repository currently demonstrates compact/graph interfaces on synthetic data and uses the deterministic synthetic provider for the runnable demo.

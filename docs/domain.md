# Domain model

## Core types

- `WellMode`: `producer`, `injector`, or `shut`.
- `WellControl`: a well identifier, mode, non-negative target rate, control mode, and structured metadata.
- `ScheduleStep`: one date with at most one control per well.
- `ControlSchedule`: chronologically ordered unique steps plus name and provenance.
- `WellState` / `FieldState`: current physical/operational state.
- `TrajectoryPoint`: predicted or measured rates, pressures, efficiency, and explicit monthly economic quantities.
- `Trajectory`: ordered date/well points, provider identity, provenance, and risk metadata.
- `Candidate`: an immutable schedule candidate with parent lineage.
- `ConstraintReport`: repaired schedule, violations, repair operations, feasibility, and validation readiness.
- `CandidateEvaluation`: constraint result, trajectory, official CHDD result, uncertainty/OOD/trust diagnostics, risk-adjusted score, and value status.

## Provenance

`Provenance` is mandatory on schedules and trajectories:

- `organizer` — source material supplied by organizers;
- `verified_high_fidelity` — reserved for a verified authoritative simulator result;
- `predicted` — learned surrogate output not verified by Model Z;
- `synthetic_mock` — artificial test/demo output.

The current repository produces no `verified_high_fidelity` trajectory.

## Invariants

- Well identifiers are strings and are never renumbered.
- Dates are unique and sorted within schedules.
- Date/well pairs are unique and sorted within trajectories.
- Rates, volumes, pressures, and efficiency must be finite and non-negative.
- Shut controls always have zero target rate.
- Duplicate controls or states are rejected at construction.
- Candidate lineage is descriptive and never mutates parent candidates.

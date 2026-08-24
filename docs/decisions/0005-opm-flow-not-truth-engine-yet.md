# ADR 0005: OPM Flow is not the authoritative truth engine yet

## Status

Accepted architectural decision; high-fidelity execution dependency currently blocked/unverified.

## Context

Organizer-provided facts:

- The organizers supplied Model Z as a reservoir simulation deck and related include files.
- The original deck contains the `PINCHREG` keyword and must remain unchanged as source material.

Experimentally verified facts:

- No successful unchanged-Model-Z OPM Flow execution, simulator parity result, or reproducible compatibility experiment is recorded in this repository.
- Therefore this repository does not currently establish OPM Flow as an authoritative high-fidelity executor for Model Z.

Architectural assumptions:

- Simulator authority requires a reproducible run of the unchanged deck plus validation of material outputs, not merely successful parsing or a modified-deck run.
- The known current dependency blocker is associated with `PINCHREG` compatibility or execution.

Unresolved unknowns:

- The exact compatible simulator, version, configuration, licensing, and runtime path remain unresolved.
- It is unknown whether OPM Flow can execute unchanged Model Z with acceptable parity in a supported environment.

## Decision

Do not treat OPM Flow as an authoritative high-fidelity execution engine for unchanged Model Z until compatibility has been demonstrated.

Do not silently alter Model Z deck semantics or physics merely to make the deck run in another simulator. Any modified-deck experiment must be clearly labeled non-authoritative and kept outside the immutable organizer original.

High-fidelity active-learning functionality remains conditional on obtaining a verified Model Z simulator path.

## Rationale

An unverified or semantically modified simulator path cannot serve as ground truth for surrogate labels, optimization validation, or final claims. Preserving the organizer deck avoids confusing simulator compatibility workarounds with authoritative reservoir behavior.

## Consequences

### Positive

- The original Model Z semantics and provenance remain protected.
- Unverified simulator output cannot silently contaminate training or evaluation data.
- Modified-deck investigations remain distinguishable from authoritative validation.

### Negative / Trade-offs

- High-fidelity label generation and active learning remain blocked.
- End-to-end simulator verification cannot proceed through OPM Flow yet.
- Compatibility investigation requires separate, explicitly scoped experiments.

## Alternatives considered

- Treating any successful modified-deck OPM Flow run as truth: rejected because semantic changes may alter physics or outputs.
- Editing `PINCHREG` or related deck content in the organizer original: prohibited because it destroys the immutable source reference.
- Assuming OPM Flow is incompatible permanently: rejected because current evidence is absence of verification, not proof of permanent incompatibility.

## Evidence

- `external/organizer/model_z/original/extracted/Model_Z/Model_Z_grid.inc` contains `PINCHREG`.
- `external/organizer/model_z/README.md` records the immutability rule and current PINCHREG warning.

No repository experiment identifier or numerical simulator result currently demonstrates unchanged-deck OPM Flow compatibility.

## Review triggers

Reconsider this decision after a reproducible unchanged-Model-Z run is documented with simulator version and configuration, required outputs are validated, and any parity or acceptance criteria are satisfied. A new ADR must explicitly supersede ADR 0005 if OPM Flow becomes authoritative.

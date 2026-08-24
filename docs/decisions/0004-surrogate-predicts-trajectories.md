# ADR 0004: Surrogate predicts trajectories

## Status

Accepted

## Context

Organizer-provided facts:

- Track 2 calls for a learned surrogate to accelerate prediction of reservoir or field behavior and support control decisions.
- Organizer validation ultimately requires valid control sequences and an economic result, with full-model verification retained for final validation where available.
- Official CHDD consumes physical and operational production information rather than an opaque learned score.

Experimentally verified facts:

- No trained surrogate, trajectory benchmark, or direct-NPV benchmark exists in this repository.
- No final feature, target, horizon, or uncertainty schema has been verified.

Architectural assumptions:

- Predicting physical and operational trajectories provides the information needed for explicit constraint checks and deterministic economic evaluation.
- Separating physical prediction from economic scoring improves auditability and error diagnosis.

Unresolved unknowns:

- Exact input state, forecast horizon, temporal resolution, output variables, uncertainty representation, and acceptance thresholds remain open.
- Availability and quality of simulator labels remain unresolved.

## Decision

The primary surrogate task is:

```text
FieldState + ControlAction
    -> future physical / operational trajectory
```

Potential outputs include:

- WOMR;
- WLPR;
- WWIR;
- BHP;
- THP;
- well state;
- other variables required by constraints and official CHDD.

The preferred evaluation pipeline is:

```text
state + actions
    -> trajectory surrogate
    -> constraints
    -> official CHDD
    -> NPV
```

Authoritative NPV must be calculated by the official deterministic CHDD implementation. Direct neural NPV prediction may be used only as an auxiliary or experimental signal.

## Rationale

Trajectory prediction preserves a physically interpretable interface between the learned model, deterministic feasibility checks, and official economics. A direct learned NPV target would conflate physical forecast error, constraint behavior, and economic calculation error.

## Consequences

### Positive

- Predicted behavior can be checked against explicit constraints.
- Official economic evaluation remains deterministic.
- Model errors can be diagnosed by variable and time step.
- The interface can support optimization and later active learning.

### Negative / Trade-offs

- Multi-output temporal prediction is more complex than scalar NPV regression.
- Training and validation require aligned trajectory labels.
- Error accumulation and uncertainty across the horizon must be managed.

## Alternatives considered

- Direct neural NPV prediction as the primary surrogate: rejected as authoritative because it bypasses physical diagnostics and duplicates official economics.
- Surrogate-free repeated high-fidelity simulation: not currently suitable as the Track 2 critical path because the task calls for accelerated learned prediction and the verified simulator path remains unresolved.

## Evidence

- `docs/organizer/Техническое_задание_хакатона_«AIOS».docx`
- `docs/organizer/AIOS_Онбординг (4).pptx`
- `docs/organizer/Методика_расчета_ЧДД_скорректированная.docx`
- `external/organizer/chdd/original/extracted/CHDD_PYTHON/chdd_model.py`

No numerical surrogate evidence exists in the repository.

## Review triggers

Reconsider the target interface if validated data show that required constraints or CHDD inputs cannot be reconstructed reliably from the predicted trajectory, or if organizer validation changes the authoritative economic pipeline.

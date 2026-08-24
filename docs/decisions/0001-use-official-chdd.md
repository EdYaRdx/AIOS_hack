# ADR 0001: Use official CHDD

## Status

Accepted

## Context

Organizer-provided facts:

- The organizers supplied a CHDD methodology and an official Python implementation for economic evaluation.
- The methodology defines the deterministic calculation of discounted cash flow and total CHDD for a well-management scenario.
- The Track 2 materials require an NPV/CHDD result and preserve final validation against organizer-provided rules.

Experimentally verified facts:

- No project experiment in this repository compares the official CHDD result with a learned economic evaluator.
- The official package contains tests and reference outputs, but they have not been executed as part of this ADR task.

Architectural assumptions:

- Predicted physical and operational trajectories can be converted into the inputs required by the official evaluator through a deterministic adapter.
- Constraint evaluation should occur before authoritative economic scoring so that infeasible candidates are not presented as valid economic optima.

Unresolved unknowns:

- The final canonical trajectory-to-CHDD data contract has not yet been implemented or verified.
- Any additional organizer validation behavior outside the supplied package remains to be confirmed.

## Decision

The organizer-provided CHDD/NPV implementation and methodology remain the authoritative economic evaluator.

The preferred pipeline is:

```text
surrogate trajectory
    -> deterministic constraint evaluation
    -> official CHDD implementation
    -> NPV
```

The surrogate must not replace official CHDD as the authoritative economic calculator. Project code must wrap or adapt the official implementation outside its immutable original directory.

## Rationale

CHDD is explicitly defined by the organizers. Replacing it with a learned approximation would introduce avoidable economic-model error and another validation surface without changing the official scoring definition.

## Consequences

### Positive

- Economic scoring remains aligned with the supplied methodology.
- Surrogate error is kept separate from economic-calculation error.
- CHDD calculations remain deterministic and auditable.

### Negative / Trade-offs

- A stable trajectory-to-CHDD adapter and strict data contract are required.
- Evaluation speed remains partly constrained by the official implementation.
- Changes to the organizer package may require adapter maintenance.

## Alternatives considered

- Direct neural NPV prediction as the primary scorer: rejected because it approximates an already available deterministic authority. It may be explored only as an auxiliary experimental signal.
- Reimplementing CHDD in project code: rejected because duplicate formulas could drift from the official source.

## Evidence

- `docs/organizer/Методика_расчета_ЧДД_скорректированная.docx`
- `docs/organizer/Техническое_задание_хакатона_«AIOS».docx`
- `external/organizer/chdd/original/extracted/CHDD_PYTHON/chdd_model.py`
- `external/organizer/chdd/original/extracted/CHDD_PYTHON/README.md`

No project numerical benchmark supports replacing official CHDD.

## Review triggers

Reconsider this decision if the organizers publish a superseding authoritative evaluator, materially revise the methodology, or provide validated evidence that another implementation is required for official scoring.

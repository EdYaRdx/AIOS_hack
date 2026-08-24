# ADR 0003: Hierarchical mixed-variable action space

## Status

Accepted

## Context

Organizer-provided facts:

- The task requires well-control sequences that can include opening, stopping, rate changes, and producer-to-injector conversion while respecting constraints.
- Track 2 is expected to remain scalable as the number of wells and scenario complexity increase.

Experimentally verified facts:

- No project benchmark currently compares flat and hierarchical action representations.
- No implemented optimizer or canonical action schema exists in the repository.

Architectural assumptions:

- A flat default representation grows approximately with `wells x time x control variables` and includes many low-value combinations.
- Expensive discrete interventions are relatively sparse compared with continuous or bounded operating corrections.

Unresolved unknowns:

- The final regional partitioning, time resolution, bounds, and repair rules are not yet defined.
- The best division of authority between hierarchy levels has not been experimentally established.

## Decision

Do not optimize all wells independently at every time step as a flat vector by default. Use a hierarchical mixed-variable action representation.

Upper level:

- START;
- STOP;
- producer-to-injector conversion;
- other sparse, expensive discrete interventions.

Regional level:

- production targets;
- injection targets;
- pressure-support or compensation targets when supported by available data and validated constraints.

Lower level:

- bounded per-well corrections.

## Rationale

The naive action space grows approximately as `wells x time x control variables` and is unnecessarily large. Separating sparse interventions, regional allocation, and local correction reduces effective dimensionality without removing local control.

## Consequences

### Positive

- Candidate search can focus on the most consequential discrete choices.
- Regional coordination and local feasibility can be handled at appropriate levels.
- The representation is compatible with mixed discrete and continuous search methods.

### Negative / Trade-offs

- The hierarchy introduces allocation and reconciliation logic.
- Poor regional definitions or bounds can exclude useful solutions.
- Cross-level conflicts require deterministic validation and repair.

## Alternatives considered

- One flat per-well, per-time-step vector: rejected as the default because of dimensional growth and weak structural guidance.
- Only field-level aggregate controls: rejected because they remove necessary local well control.
- Only independent per-well controllers: rejected because they do not naturally enforce field and regional coordination.

## Evidence

- `docs/organizer/Техническое_задание_хакатона_«AIOS».docx`
- `docs/organizer/AIOS_Онбординг (4).pptx`

No numerical benchmark of action-space representations exists in the repository.

## Review triggers

Reconsider the hierarchy if validated experiments show that a flat or differently factored representation provides better feasible solutions within the same compute budget, or if organizer constraints require a different control granularity.

# Repository guidance

## ADR governance

Before changing any of the following, inspect all Accepted Architecture Decision Records in `docs/decisions/`:

- system architecture;
- simulator source of truth;
- CHDD behavior;
- optimization strategy;
- action-space design;
- surrogate interfaces;
- MAS responsibility boundaries.

Accepted ADRs are historical records. Do not silently rewrite an Accepted decision to introduce a new architecture. Create a new ADR that explicitly supersedes the earlier ADR. Factual typo and path corrections may be made in place when they do not change the decision.

Organizer-provided materials and authoritative external originals remain higher-priority sources of truth than project architectural assumptions. If an ADR conflicts with organizer requirements or newly verified evidence, document the conflict and propose a superseding ADR before changing implementation behavior.

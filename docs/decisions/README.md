# Architectural decision records

An Architecture Decision Record (ADR) is a durable record of an important architectural choice, its context, rationale, consequences, evidence, and conditions for later review.

Create a new ADR when a decision materially changes system boundaries, a source of truth, a critical numerical strategy, or another constraint that future contributors must understand. Do not use ADRs for routine implementation details.

Once an ADR is Accepted, preserve it as a historical record. Factual typo or path corrections are allowed, but a changed architectural decision requires a new ADR that explicitly declares which earlier ADR it supersedes.

| ADR | Decision | Status |
|---|---|---|
| [0001](0001-use-official-chdd.md) | Use official CHDD | Accepted |
| [0002](0002-no-marl-critical-path.md) | No MARL in critical path | Accepted |
| [0003](0003-hierarchical-action-space.md) | Hierarchical mixed-variable action space | Accepted |
| [0004](0004-surrogate-predicts-trajectories.md) | Surrogate predicts trajectories | Accepted |
| [0005](0005-opm-flow-not-truth-engine-yet.md) | OPM Flow not authoritative truth engine yet | Accepted / dependency blocked |

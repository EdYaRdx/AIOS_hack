# ADR 0002: No MARL in critical path

## Status

Accepted

## Context

Organizer-provided facts:

- Track 2 requires a scalable multi-agent system and permits learned surrogate models.
- The organizer materials discuss reinforcement learning and multi-agent systems, but do not provide repository evidence that MARL is the required or best numerical optimizer for Model Z.

Experimentally verified facts:

- No MARL-versus-numerical-search experiment or benchmark is recorded in this repository.
- No verified cheap training environment or simulator label corpus is present in the repository.

Architectural assumptions:

- Transparent constrained numerical search offers a more inspectable initial critical path while simulator access, labels, rewards, and constraint handling remain unresolved.
- MAS responsibilities can remain tool-driven without making language-model agents or MARL policies the numerical source of well rates.

Unresolved unknowns:

- MARL sample efficiency, constraint compliance, and transfer quality for Model Z are unknown.
- The eventual cost and reliability of a verified simulator or surrogate environment are unknown.

## Decision

MARL/RL must not be the primary numerical optimization engine in the current critical path.

Primary optimization should use transparent constrained numerical search, such as:

- beam or candidate search for sparse discrete interventions;
- CMA-ES;
- Differential Evolution;
- another justified derivative-free optimizer.

RL/MARL may later be evaluated experimentally only if a reliable cheap environment exists, sufficient simulator labels exist, rewards and constraints can be validated, and transfer to Model Z can be demonstrated.

This decision does not claim that MARL is experimentally inferior.

## Rationale

The current repository lacks the environment, evidence, and validated constraint treatment needed to make MARL a dependable optimization dependency. Transparent search methods expose candidate generation, feasibility decisions, and objective evaluation more directly.

## Consequences

### Positive

- The critical optimization path remains inspectable and reproducible.
- Constraint handling and official CHDD evaluation can remain explicit.
- MARL research can proceed independently without blocking the baseline system.

### Negative / Trade-offs

- Derivative-free search may require many surrogate evaluations.
- The selected search strategy may need substantial tuning for mixed variables.
- Potential benefits of learned policies are deferred rather than resolved.

## Alternatives considered

- MARL as the initial primary optimizer: deferred because the required environment and transfer evidence do not exist in the repository.
- Language-model agents directly choosing final well rates: rejected for the critical numerical path because it would bypass deterministic optimization and validation boundaries.

## Evidence

- `docs/organizer/AIOS_Лекция.pptx`
- `docs/organizer/AIOS_Онбординг (4).pptx`
- `docs/internal/prompts/prompt_10.md`

No numerical comparison between MARL and the listed numerical optimizers is available.

## Review triggers

Reconsider this decision after a reproducible experiment demonstrates a reliable cheap environment, validated reward and constraint behavior, adequate sample efficiency, and successful transfer to unchanged Model Z. A replacement decision must supersede ADR 0002 explicitly.

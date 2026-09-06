# ADR 0008: Keep strict OPM as a bounded physical verification lane

- Status: Accepted
- Date: 2026-09-06
- Extends: ADR 0005 (surrogate boundary and simulator truth)

## Decision

The normal optimization path remains surrogate-backed and continues to score
candidate trajectories through `OfficialChddAdapter`. Strict OPM is exposed as
a separate, explicitly requested `PhysicalVerificationService` for approved
candidate identities. It is not a normal `TrajectoryProvider`, is not invoked
by the optimizer, and cannot overwrite a predicted `RunResult`.

The first approved identity is the H14-001 golden incumbent. The service uses a
manifest-approved schedule, immutable organizer inputs, a fresh work directory,
the digest-pinned OPM image, and the existing upstream replay implementation.

## Consequences

Physical results carry `PROVISIONAL_STRICT_OPM` and preserve their own hashes,
trajectory identity, and Official CHDD values. Organizer-native verification
remains a separate claim state. Browser clients cannot submit arbitrary host
paths or shell commands. Expensive replay is serialized within one service
instance and unavailable prerequisites produce typed blocked results.

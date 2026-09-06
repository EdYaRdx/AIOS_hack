# Phase 17 release-candidate evidence

This directory is a historical Phase 17 evidence snapshot. The current
authoritative release receipt is maintained by
`experiments/final_claim_manifest.json` and
`experiments/phase18/final_status.md`; this evidence remains preserved and is
not the active release manifest.

This directory contains the product contract for the bounded H14-001 physical
verification lane and the minimum externally delivered surrogate artifact.

## Physical verification

The tracked golden schedule is a byte-preserved copy of the Phase 14 H14-001
candidate. It is not a hand-edited replacement for the organizer schedule.
The approved command is:

```powershell
.\.venv\Scripts\aios-track2.exe verify-golden-physical
```

The command accepts no schedule path. It resolves only the manifest-approved
H14-001 schedule, runs the pinned strict OPM image in a fresh work directory,
and scores the resulting trajectory through the existing Official CHDD method.
The result is `PROVISIONAL_STRICT_OPM`, never organizer-native verification.

The parser audit records 186 changed monthly controls for injector well 6,
from RATE 180 to RATE 200, over 2007-01-01 through 2025-08-01. The replay
manifest and trajectory hashes are the strongest available evidence of their
effective application; strict OPM does not expose a per-command semantic trace.

## Artifact delivery

Check the external artifact without loading PyTorch:

```powershell
.\.venv\Scripts\aios-track2.exe artifacts status
.\.venv\Scripts\aios-track2.exe artifacts verify
```

The package contains `artifact_manifest.json`, not the ignored checkpoint.
Copy the supplied artifact to the declared repository-relative path and verify
its checkpoint hash before selecting `team_surrogate`. `known_stub` and
`synthetic_mock` do not require it.

## Evidence boundary

The incumbent value `11918.286708230084` M RUB against the physical baseline
`11773.948156824054` M RUB is a local strict-OPM result. It is reported
separately from predicted surrogate CHDD and cannot be called organizer-native
Model Z or submission NPV.

The machine-readable product evidence also records an exact-match comparison
of original and replay trajectory totals, plus the descriptive Official CHDD
economic decomposition. Those records are evidence summaries, not causal
claims about individual reservoir or economic components.

## Release checks

The second independent golden replay succeeded with the same Official CHDD and
zero absolute difference. A clean local clone reproduced the offline
`phase1.known_stub` optimization path from the implementation commit. The
`aios-track2:phase17` Docker image was rebuilt successfully and its HTTP smoke
returned `200` with the three-scenario catalog. The release package is built
from release candidate `f678acaf411d410a8379596ba4ecacbbfff08a99`; its
deterministic archive SHA-256 is
`cc88108fc70b5ebee9c8aa594b9345e7195c39daf269f5a84f425c535238b6af`.
The final claim manifest records this as a receipt after archive creation; the
archive's own `package_manifest.json` records its source commit and per-file
hashes.

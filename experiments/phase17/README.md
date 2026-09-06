# Phase 17 release-candidate evidence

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

## Release checks

The second independent golden replay succeeded with the same Official CHDD and
zero absolute difference. A clean local clone reproduced the offline
`phase1.known_stub` optimization path from the implementation commit. The
`aios-track2:phase17` Docker image was rebuilt successfully and its HTTP smoke
returned `200` with the three-scenario catalog. The release package is built
from the final release commit; its hash is recorded in the release report, not
embedded in this package's own manifest.

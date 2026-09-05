# Phase 13.1 corrective hardening

This compact evidence package addresses five targeted findings from the Phase
13 review. It does not change numerical defaults, CHDD, surrogate inference,
organizer originals, BLIND data, or the physical replay result.

## Records

| File | Meaning |
|---|---|
| `opm_capability.json` | Typed dry capability check for native commands, Docker daemon/image, project runner, and required inputs |
| `search_ordering_diagnostic.md` | Generator/admission ordering and action-family composition evidence |
| `review.md` | Skeptical review and classifications |
| `corrective_pass2.md` | Corrective action and regression outcome |
| `final_status.md` | Corrective gate decision and flags |

Regenerate the capability record from the repository root with:

```powershell
\.venv\Scripts\python.exe experiments/phase13/corrective_13_1/check_opm_capability.py
```

The check only calls native command discovery, Docker version/image inspect,
and local input/hash checks. It never runs Flow or performs a physical replay.

## Result

The current environment has a working Docker daemon, the audited digest-pinned
OPM image, required Model Z inputs, and no native `flow`/`opm` or configured
project runner. Therefore Docker strict OPM is executable at the capability
boundary, but `PHYSICAL_EVIDENCE_READY` remains false until a bounded replay is
actually run and independently reviewed.

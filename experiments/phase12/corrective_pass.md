# Phase 12 second corrective pass

The feasible high-value findings were corrected after the first audit:

1. `baseline_response` now has a typed dual-normalizer/runtime-context path;
   its control tensor contains the package's 26 declared features and the
   private model receives an explicit baseline reference tensor.
2. Challenger and ensemble provider identities are catalogued, configured and
   surfaced with artifact provenance. The ensemble calls all three members.
3. `CandidateSet` freezes one model-independent schedule set and records logical
   and rendered schedule hashes.
4. The API now injects approved artifact paths from the provider catalog when a
   UI-selected challenger or ensemble is not the scenario's configured
   provider.

No economics, constraints, optimizer action semantics or organizer originals
were changed. The affected acceptance/tests and same-schedule benchmark were
rerun.

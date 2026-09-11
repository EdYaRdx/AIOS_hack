# AIOS Track 2 submission gate

The only authoritative state is `submission_manifest.json`. It currently
fails closed: no candidate is `SUBMISSION_APPROVED` under the published final
Track 2 constraint profile.

This submission gate is separate from code-freeze readiness. A predicted
schedule that has survived exact writer/parser round-trip, the AIOS-only period
gate, and the mandatory-repair gate is exported as a non-final
`PHYSICAL_VALIDATION_REQUIRED` candidate with its SHA-256 and provenance. An
unknown surrogate-only pressure or BHP result does not block this Strict OPM
input. It still cannot claim final constraint PASS, final CHDD, or use the
final-submission download. The lifecycle is `PREDICTED`/`SCREENING` ->
`PHYSICAL_VALIDATION_REQUIRED` -> `PHYSICAL_VERIFIED` ->
`SUBMISSION_APPROVED`.

## Historical physical reference

- Candidate: `R1-W6-RATE195` (`PRE_FINAL_CONSTRAINTS_PHYSICAL_REFERENCE`)
- Control: well `6`, injector, `RATE195`, effective `2007-01-01`
- Horizon: 224 months, from `2007-01-01` through `2025-08-01`
- Official CHDD: `11919.928708790138 M RUB`
- Baseline: `11773.948156824054 M RUB`
- Delta: `+145.98055196608402 M RUB` (`+1.2398606654427577%`)
- Evidence: `PROVISIONAL_STRICT_OPM`, two reproductions, absolute difference `0.0`
- Final-profile repair compliance: **false** (well 6 must be SHUT from
  `2009-12-01` to `2010-04-01` exclusive)
- Submission eligible: **false**
- AIOS management and Official CHDD period: `2007-01-01` through `2025-08-01`
- Historical economics and historical controls in this submission: **false**

The legacy `wells_schedule.inc` is a byte-identical snapshot of this historical
R1 schedule. It is not served by the final-submission endpoint. The physical
reference endpoint serves the registry-owned source after SHA validation.

`H14-001-consensus-injector-6-rate-200` is retained as historical evidence and
is not the current product incumbent.

The schedule and Official CHDD receipt refer to the same candidate
`R1-W6-RATE195`; this is a local provisional physical handoff, not an
organizer-native submission result.

## Predicted surrogate lane

The canonical `team_surrogate` result is a separate screening lane. Artifact
`wellst-v1-ec95df7f7c95` is repository-owned at the path declared in
`experiments/phase17/artifact_manifest.json`; no manual model download is
required. The frozen width evidence is:

- width 2: best predicted CHDD `5233.225588`;
- width 16: best predicted CHDD `5235.051104`;
- width 32: best predicted CHDD `5235.051104`.

These values are predicted CHDD, not strict-OPM proof or organizer-native NPV.
MAS is currently `OPTIONAL_MAS`: under the matched typed-policy A/B it is
functional and traceable, but no additional numerical or physical value is
demonstrated.

## Files

- `submission_manifest.json` - authoritative fail-closed submission state;
- `wells_schedule.inc` - legacy pre-final-constraints R1 snapshot, not for submission;
- `tracker_receipt.json` - claim-separated physical and predicted receipt;
- `release_state.json` - authoritative release state and readiness flags;
- `release_manifest.json` - packet and artifact contract;
- `candidate_inventory.json` - current, historical, and predicted candidates.

Use the repository runbook for installation, artifact onboarding, API checks,
and Docker startup. This packet deliberately contains no `.env`, credentials,
model weights, BLIND inputs, virtual environments, or developer caches.

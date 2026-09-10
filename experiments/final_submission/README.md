# AIOS Track 2 final submission packet

This packet is the local release handoff for the current physical incumbent.

## Current physical lane

- Candidate: `R1-W6-RATE195`
- Control: well `6`, injector, `RATE195`, effective `2007-01-01`
- Horizon: 224 months, from `2007-01-01` through `2025-08-01`
- Official CHDD: `11919.928708790138 M RUB`
- Baseline: `11773.948156824054 M RUB`
- Delta: `+145.98055196608402 M RUB` (`+1.2398606654427577%`)
- Evidence: `PROVISIONAL_STRICT_OPM`, two reproductions, absolute difference `0.0`
- Organizer-native parity and submission NPV: **not confirmed**
- AIOS management and Official CHDD period: `2007-01-01` through `2025-08-01`
- Historical economics and historical controls in this submission: **false**

`wells_schedule.inc` is a byte-identical copy of the approved R1 schedule. Its
SHA-256 is recorded in `tracker_receipt.json` and `release_manifest.json`.

`H14-001-consensus-injector-6-rate-200` is retained as historical evidence and
is not the current product incumbent.

The schedule and Official CHDD receipt refer to the same candidate
`R1-W6-RATE195`; this is a local provisional physical handoff, not an
organizer-native submission result.

## Predicted surrogate lane

The canonical `team_surrogate` result is a separate screening lane. Artifact
`wellst-v1-ec95df7f7c95` must be installed at the path declared in
`experiments/phase17/artifact_manifest.json`; model weights are not included in
this packet. The frozen width evidence is:

- width 2: best predicted CHDD `5233.225588`;
- width 16: best predicted CHDD `5235.051104`;
- width 32: best predicted CHDD `5235.051104`.

These values are predicted CHDD, not strict-OPM proof or organizer-native NPV.
MAS is currently `OPTIONAL_MAS`: under the matched typed-policy A/B it is
functional and traceable, but no additional numerical or physical value is
demonstrated.

## Files

- `wells_schedule.inc` - current R1 schedule for handoff;
- `tracker_receipt.json` - claim-separated physical and predicted receipt;
- `release_state.json` - authoritative release state and readiness flags;
- `release_manifest.json` - packet and artifact contract;
- `candidate_inventory.json` - current, historical, and predicted candidates.

Use the repository runbook for installation, artifact onboarding, API checks,
and Docker startup. This packet deliberately contains no `.env`, credentials,
model weights, BLIND inputs, virtual environments, or developer caches.

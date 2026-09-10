# Final Corrective Production / Submission Pass

Date: 2026-09-10

## Result

The corrective pass is complete as an uncommitted local release review. The
current physical incumbent is `R1-W6-RATE195`: well 6 injector `RATE195`,
Official CHDD `11919.928708790138` M RUB, delta `145.98055196608402` M RUB,
uplift `1.2398606654427577%`, reproduced 2/2 with absolute diff `0.0`.

The schedule and CHDD refer to the same candidate and the AIOS management
period is `2007-01-01` through `2025-08-01`. The approved schedule SHA256 is
`001334e2bf32e9583e2a65605fd4e7cf25990574a09f15c9b31fdedf8ec5257b`.

Predicted surrogate evidence remains a separate lane. The canonical artifact
is `wellst-v1-ec95df7f7c95`; the current evidence is screening/provisional and
does not claim strict OPM or organizer-native NPV. MAS is optional/advisory and
its physical benefit is not proven.

## Corrective changes

- Fixed the UI provider preflight to use the authoritative `available === true`
  flag and added a regression assertion.
- Aligned README, active readiness docs, release seal, claim manifest and
  historical markers around the current R1 incumbent.
- Refreshed the ignored tracker packet with explicit AIOS-period, authority,
  replay and same-candidate fields.
- Added this triage, validation, preflight and explicit commit-plan packet.
- Did not change organizer originals, economics, optimizer architecture or
  schedules; did not run a new Strict OPM replay.

## Validation

`236 passed`; compileall, pip check and git diff check passed. A fresh Docker
image `aios-track2:final-corrective-20260910` built successfully. The image
passes root/status/canonical inspector smoke, outside-catalog rejection and
schedule download with the read-only exact artifact mounted. A clean image
without that external artifact fails closed as designed. Live MAS ON requires
LLM credentials and is therefore not reported as a clean-environment success.

The release ZIP is `outputs/aios-track2-release-candidate-20260910.zip` with
raw SHA256 `de2bfb47646e00143932a0b5899b8c622241b41755de720a16ef7964937a9423`
and canonical SHA256
`e53a51ffa03f6f4c8774fa76479cdb79bfb142d97492234219fa48e80494db20`.

## Remaining gates

The remaining high/medium items are external or deployment-bound: organizer
native Model Z parity/protected labels, separate surrogate artifact delivery,
live LLM credentials, and the ignored tracker packet's final delivery channel.
The worktree is intentionally uncommitted; `git_commit_plan.md` lists exact
categories and explicit staging commands. No push was performed.

# Final Production Search / MAS A/B Audit

**Date:** 2026-09-10
**Scenario:** `baseline-real-initial-state-v1`
**Provider:** `team_surrogate` / `wellst-v1-ec95df7f7c95`
**Fidelity:** predicted surrogate CHDD; not Strict OPM and not submission NPV

## Executive result

The canonical fixed-policy A/B is reproducible and numerically stable:

| Mode | Baseline predicted CHDD | Best predicted CHDD | Delta | Candidates admitted |
|---|---:|---:|---:|---:|
| MAS OFF | 5185.243089 | 5235.051104 | 49.808016 | 16 |
| MAS ON | 5185.243089 | 5235.051104 | 49.808016 | 16 |

The two modes use the same typed `evidence_fixed_mas` scope, seed `42`,
budget `256`, width `16`, constraints, beam `1`, iterations `1`, surrogate and
Official CHDD. MAS is functional and produces an agent trace, but it does not
add a distinct admitted candidate pool in this controlled comparison. The
correct product policy is therefore **MAS optional/advisory**, not MAS forced ON.

The previous width evidence remains:

- width 2: best predicted CHDD `5233.225588`;
- width 16: best predicted CHDD `5235.051104`;
- width 32: best predicted CHDD `5235.051104`.

## Candidate and physical evidence

The fixed pool contains 16 candidates, 8 single-well and 8 multi-well, with
admitted wells `6, 63, 66, 76`. It contains `STOP` and
`RATE_PLATEAU_CHANGE`; `START` and regional scale families are absent from the
admitted pool for this scenario. The generator reports 18 floor candidates,
with 8 floor records surviving admission after the post-audit floor fix.

The physical corpus contains 15 campaign-selected provisional Strict OPM rows
(8 positive, 7 negative). The search exposes all three requested positive
well/action families at scope level, but only 2/3 are represented by admitted
candidate families; exact physical candidate-ID recall is 0/3 and top-k exact
recall is not comparable because generated IDs are not corpus IDs. MAS does not
improve these figures. `MAS_PHYSICAL_VALUE_SUPPORTED` remains false.

The authoritative current physical incumbent remains:

`R1-W6-RATE195` -> `11919.928708790138` M RUB, delta
`145.98055196608402` M RUB, uplift `1.2398606654427577%`, two reproductions,
absolute difference `0.0`. H14-001 remains historical physical evidence.

## Red-team outcome

The audit found and fixed one HIGH defect in balanced multiwell admission:
when MAS omitted every action family, the deterministic floor was generated but
discarded. The fix reserves bounded representatives for `STOP`, `RATE_DOWN`,
and `RATE_UP` before the balanced pool fills the remaining cap. The three
coverage-floor omission variants now remain bounded and retain all three floor
families.

Horizon overflow is clamped only on the live MAS path and recorded in
`intent_repairs`; `direction=mixed` is normalized to `both`; unknown wells and
role-incompatible action families fail closed. The committee accepts identical
candidate sets, rejects missing candidates with `CommitteeCandidateSetMismatch`,
and preserves ranking under within-model absolute scale changes.

The live API smoke completed with HTTP 200 and transparent fallback from the
requested `fireworks` route to reported `openrouter`. That fallback is not
counted as provider-specific evidence. The API MAS smoke also exercised a
second planning iteration at budget 2; it reproduced the narrow best
`5233.225588` without a regression.

The fresh Docker smoke (`aios-track2:final-ab-20260910`) returned UI `200`,
listed all three scenarios, exposed the canonical inspector, and returned the
current physical capability route with `200`. Canonical MAS OFF completed and
its schedule endpoint returned `200`, reproducing `5233.225588`. A real live-
LLM MAS container smoke also completed with trace count `9`, but selected
`5197.368281`; this is operational evidence only, is not comparable to the
deterministic typed-policy A/B, and is excluded from MAS value claims.

## Final answers

1. **Does MAS discover useful candidates beyond the deterministic floor?**  Not
   in the fair fixed-policy A/B: no new admitted wells, families or candidates.
   It is operationally functional but its physical/numerical value is not
   demonstrated.
2. **Does MAS improve known physical-positive recall?**  No. The controlled
   recall metrics are unchanged and exact physical schedule recall is not
   demonstrated.
3. **Does MAS create regressions?**  No after the floor admission fix. The
   tested horizon repair, invalid-intent fail-closed behavior, committee
   guards, second iteration and fallback provenance remain intact.

## Readiness flags

```text
NUMERICAL_SEARCH_RUNTIME_READY=true
CURRENT_PHYSICAL_INCUMBENT_CONSISTENT=true
MAS_FUNCTIONAL=true
MAS_ADDS_UNIQUE_VALUE=false
MAS_PHYSICAL_VALUE_SUPPORTED=false
DETERMINISTIC_COVERAGE_FLOOR_VERIFIED=true
COMMITTEE_FAIL_CLOSED_VERIFIED=true
FALLBACK_TRANSPARENT=true
CANONICAL_MAS_POLICY=OPTIONAL_MAS
HIGH_CRITICAL_DEFECTS=0
PUSHED=false
```

The final release remains provisional: high-fidelity Model Z verification,
organizer-native parity and submission NPV are not claimed.

## Verification commands

- `235 passed`;
- `python -m compileall -q src tests` passed;
- `python -m pip check` reported no broken requirements;
- `git diff --check` passed (only normal LF/CRLF warnings);
- fresh Docker build and HTTP/UI/API smoke passed;
- no Strict OPM replay was executed and nothing was pushed.

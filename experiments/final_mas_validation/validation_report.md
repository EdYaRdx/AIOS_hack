# Final MAS validation report

Date: 2026-09-11. Scope: multi-agent planning/orchestration and traceability.
The physical incumbent, submitted physical schedule, Official CHDD evidence,
surrogate equations, and numerical optimizer authority were kept unchanged.

## Evidence

- `live_mas_smoke.json`: three real Polza-backed structured calls with actual
  route/model/fallback provenance.
- `offline_mas_smoke.json`: deterministic three-role typed analogue with zero
  LLM calls.
- `mas_off_vs_offline_vs_live.json`: canonical 103×224 A/B/C on equal core
  inputs.
- `failure_modes.json`: failure campaign and truthful fallback taxonomy.
- `performance.json`: bounded call count, latency, context and retry evidence.

The canonical equal-budget comparison produced the same numerical result in all
three modes, while the typed intent metadata and compiled SearchPlan differed.
This demonstrates planning/orchestration impact without claiming an unproven
NPV benefit for MAS.

## Acceptance outcome

The system has independent Production and Injection planner invocations,
distinct role prompts and contexts, a separate Coordinator call, typed intent
messages, explicit conflict evidence, bounded optional review, deterministic
coverage floor, and a visible UI summary with expandable raw MAS JSON.

Live provider fallback is reported honestly: the smoke used Polza with
requested route `fireworks`, actual route `openrouter`, and
`fallback_used=true`. This is a successful bounded live MAS execution through
the configured Polza gateway, but it is not represented as a pinned Fireworks
route.

No push was performed. The required local commit is created only after the
full validation gate passes.

## Final gate evidence

- `pytest -q`: **250 passed, 6 skipped**.
- `compileall`: **PASS**.
- `pip check`: **PASS**.
- `git diff --check`: **PASS** (only normal LF/CRLF notices).
- Fresh `docker compose up --build -d`: **PASS**; service healthcheck is
  healthy and container offline smoke exits 0.
- Browser UI smoke: **PASS**; MAS result visibly shows status, three core
  roles, typed proposals, coordination/conflict area, compiled SearchPlan,
  numerical authority note, and expandable raw MAS JSON.

# Pre-surrogate release snapshot

Дата: 2026-08-30
Состояние: documentation freeze prepared; commit, tag и push не выполнялись.
Commit: pending release commit

## Snapshot

**PRE-SURROGATE PHASE 4 COMPLETE**

## Verified

- numerical runtime hardening и sparse hierarchical optimizer;
- official CHDD authority и baseline/optimized evaluation;
- frozen `TrajectoryProvider` boundary и trajectory validation;
- live Polza LLM/MAS path с typed outputs, bounded tools и provenance;
- FastAPI experiment API, UI, history и schedule download;
- deterministic artifact generation и parser parse-back;
- current regression suite: **88 passed**;
- `compileall`, `pip check` и `git diff --check`.

## Live acceptance evidence

Model: `deepseek/deepseek-v4-flash-0731`. Production Planner: 20/20.
Injection Planner: 20/20. Coordinator: 9/10. Final `llm-smoke`: PASS.
Known-stub MAS ON E2E: 3/3. Synthetic MAS ON E2E: 3/3. Full MAS API POST: 3/3
HTTP 200. Current production policy is `routing_mode=auto` with
`allow_fallbacks=true`; configured preference is `fireworks`, successful calls
reported `openrouter`, and provenance records the actual route.

## Quality note

MAS OFF has development-provider uplift:

- known-stub: `1.075250 -> 2.631125`;
- synthetic: `3.222725 -> 3.879770`.

MAS ON can currently over-constrain SearchPlan by choosing
`producer_regional_scale` when `producer_regional_factors=[]`; the result can
remain baseline with no generated alternative. This is planner tuning backlog,
not a numerical-core or CHDD failure, and was not changed in this freeze.

## Pending

- real team surrogate integration;
- verified trajectory labels and high-fidelity unchanged Model Z execution;
- complete organizer validation profile;
- final submission optimization and NPV evidence;
- human decision on organizer asset publication scope.

## Readiness

```text
NUMERICAL_RUNTIME_HARDENED = true
CORE_INTEGRATION_READY = true
SPARSE_HIERARCHICAL_OPTIMIZER_READY = true
LIVE_LLM_PROVIDER_READY = true
POLZA_LIVE_SMOKE_PASSED = true
REAL_LLM_MAS_READY = true
EXPERIMENT_API_READY = true
EXPERIMENT_UI_READY = true
TEAM_SURROGATE_SLOT_READY = true
REAL_SURROGATE_READY = false
HIGH_FIDELITY_MODEL_Z_VERIFIED = false
SUBMISSION_READY = false
```

Synthetic/stub CHDD is not verified Model Z NPV. Organizer originals remain
immutable and are not modified by this snapshot.

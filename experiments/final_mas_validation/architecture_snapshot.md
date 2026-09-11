# Final MAS architecture snapshot

Date: 2026-09-11

The productionized runtime has three logical roles:

1. `production_planner` — independent producer-scoped context and
   `ProductionSearchIntent`.
2. `injection_planner` — independent injector-scoped context and
   `InjectionSearchIntent`; it does not receive the production proposal.
3. `coordinator` — receives both typed intents plus bounded coordination
   evidence and returns `CoordinatorPayload` / `CoordinatorDecision`.

The compiler converts the decision into `SearchPlan`; the numerical optimizer
creates rates, constraints validate/repair schedules, the trajectory provider
produces trajectories, and `OfficialChddAdapter` remains the only economic
authority. No LLM output can contain authoritative rates, a trajectory, a
ranking, CHDD/NPV, or a constraint bypass.

Each live invocation records `agent_name`, request/invocation ID, role prompt
ID and hash, bounded input summary and size, typed output size, provider/model
provenance, fallback status, latency, retry count, and schema status. The
trace intentionally excludes hidden chain-of-thought.

`offline` runs the same three typed roles through a deterministic implementation
with `OFFLINE_TYPED` trace entries. A live failure produces explicit
`LIVE_FAILED`, `OFFLINE_FALLBACK`, and `DETERMINISTIC_COVERAGE` entries and
never becomes a successful live result. At most one coordinator review is
allowed (`max_iterations` is 1 or 2).

The canonical physical incumbent, submitted physical schedule, and Official
CHDD evidence are outside this MAS lane and were not changed.

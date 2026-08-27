# Research: MAS and LLM Design

Review date: 2026-08-27

## Current MAS

SOURCE-CODE FACT:

- Roles are defined in `AgentRole`.
- `OfflineFieldCoordinator` orchestrates deterministic tools.
- `NumericalPlanningTools` exposes diagnose, optimize, and verify.
- `ToolDrivenLlmCoordinator` wraps an optional `StructuredReasoner`.
- Prompt files are short role guardrails, not full production prompts.

Current role reality:

| Role | Current reality | Keep? | Redesign need |
|---|---|---|---|
| Field Coordinator | Real orchestration | Yes | Make scenario-aware and evidence-driven |
| Production Planning | Trace-only | Yes | Needs structured production diagnostics and search intent |
| Injection / PPD Planning | Trace-only | Yes | Needs injection/pressure-support diagnostics and unknown-limit handling |
| Constraint / Safety | Real deterministic check via evaluator | Yes | Needs richer validation profile and margins |
| Economics / Verification | Real but compact provenance check | Yes | Needs CHDD decomposition and submission-readiness gate |

## Is Five Agents Sensible?

ENGINEERING INFERENCE:

Five agents are sensible if they remain tool-mediated and evidence-specific. They are not sensible if each becomes a free-form chat role over raw data.

Evidence:

- The control problem naturally separates production opportunity, injection support, constraints, economic verification, and coordination.
- Current code already has safe typed traces.
- Current production/injection roles lack real logic.

Observation:

- The decomposition is defensible, but current implementation is closer to a role-labeled workflow than a multi-agent system.

Implication:

- Keep the five roles for hackathon MAS requirements, but build deterministic summaries/tools first.

Recommendation:

- Do not add more agents now.
- Do not remove roles now.
- Upgrade existing roles from trace placeholders to structured intent producers.

Confidence / missing evidence:

- Medium-high. The role split fits the domain, but real usefulness depends on tool quality and scenario data.

## What MAS Should Actually Do

The MAS should not optimize rates itself. It should organize evidence.

Recommended responsibilities:

```text
Production Planning
    -> identifies producers, windows, and regions worth searching
    -> returns production search intent

Injection / PPD Planning
    -> identifies injector regions and pressure-support hypotheses
    -> returns injection search intent and unknown constraints

Constraint / Safety
    -> calls deterministic constraint validation
    -> returns feasibility, repairs, unknowns, and blocking issues

Economics / Verification
    -> calls official CHDD diagnostics
    -> returns value decomposition and provenance status

Field Coordinator
    -> composes intents into optimizer configuration
    -> invokes deterministic search
    -> compares candidate evidence
    -> explains selected candidate and limitations
```

## Deterministic Tools Agents Need

P0/P1 tool set:

- `summarize_current_schedule`
- `summarize_model_z_history`
- `summarize_regions`
- `evaluate_constraints`
- `estimate_trust_region_distance`
- `run_candidate_search`
- `compare_candidates`
- `evaluate_chdd`
- `decompose_chdd_delta`
- `write_schedule_artifact`
- `validate_schedule_parseback`

P2 after real surrogate:

- `query_provider_status`
- `predict_candidate_batch`
- `rank_high_uncertainty_candidates`
- `explain_ood_features`
- `compare_surrogate_versions`

## What Information Should Go to an LLM

ENGINEERING INFERENCE:

Send compact, deterministic summaries:

- scenario id and objective;
- current field/schedule summary;
- top producers/injectors by controls or recent predicted contribution;
- region summaries;
- candidate summaries;
- constraint report;
- CHDD decomposition;
- uncertainty/OOD summary;
- tool traces;
- explicit evidence labels.

Avoid:

- huge raw schedules;
- full raw trajectories;
- official source files;
- unbounded prompt dumps of 103 wells x 370 dates.

Recommendation:

- LLM input should be a `ScenarioBrief` produced by deterministic code.
- Agents can request additional tool summaries by id.

Confidence:

- High. This keeps prompts small, reproducible, and auditable.

## What Must Never Be Delegated to an LLM

Deterministic only:

- final numerical well rates;
- hard constraints and repair;
- CHDD formulas;
- trajectory prediction;
- Model Z verification claims;
- schedule writing semantics;
- secret handling;
- final submission readiness;
- modification of organizer originals.

Rationale:

- These are numerical authority, source-of-truth, or reproducibility boundaries.

## Structured Agent Outputs

Production Planning output:

```json
{
  "role": "production_planning",
  "search_intent": {
    "target_wells": [],
    "target_regions": [],
    "window": {"start": "YYYY-MM-DD", "months": 0},
    "direction": "increase | decrease | hold | shut_review",
    "reason_codes": []
  },
  "constraints_to_check": [],
  "confidence": "low | medium | high"
}
```

Injection / PPD output:

```json
{
  "role": "injection_ppd_planning",
  "search_intent": {
    "target_injectors": [],
    "target_regions": [],
    "direction": "increase | decrease | hold | conversion_review",
    "pressure_support_hypothesis": ""
  },
  "unknowns": [],
  "constraints_to_check": []
}
```

Constraint / Safety output:

```json
{
  "role": "constraint_safety",
  "feasible": true,
  "validation_ready": false,
  "hard_violations": [],
  "repairs": [],
  "unknown_constraints": []
}
```

Economics / Verification output:

```json
{
  "role": "economics_verification",
  "official_chdd_used": true,
  "economic_value_status": "predicted_unverified_by_model_z",
  "chdd_delta_drivers": [],
  "submission_claim_allowed": false
}
```

Field Coordinator output:

```json
{
  "role": "field_coordinator",
  "decision": "search | accept | reject | escalate",
  "optimizer_request": {},
  "selected_candidate_id": null,
  "evidence_used": [],
  "limitations": []
}
```

## LLM Provider Architecture

Use:

```text
MAS Agent
    -> LlmClient interface
    -> OfflineDeterministicLlmClient
    -> PolzaLlmClient or other provider
```

SOURCE-CODE FACT:

- Current code has `StructuredReasoner`, but no `LlmClient`.

EXTERNAL DOC OBSERVATION:

- Polza.ai documentation presents OpenAI-compatible API with Bearer auth, Chat Completions, Responses, tools, and JSON-schema structured output.

Recommendation:

- Add `LlmClient` only after deterministic scenario workflow exists.
- Keep offline default.
- Use JSON schema validation for all outputs.
- Log prompt version and response metadata with secrets redacted.

Confidence / missing evidence:

- Medium. Docs indicate compatibility, but account-level limits/model behavior still need verification.

## What Should Move

ENGINEERING INFERENCE:

- Production and injection role logic should not live as hard-coded traces inside `OfflineFieldCoordinator`.
- It should move into deterministic summary generators plus agent-specific structured policies.
- `OfflineFieldCoordinator` should coordinate agent outputs, not fabricate all role traces itself.

Recommendation:

- P1: introduce role runner classes or functions returning typed outputs.
- Keep coordinator responsible for orchestration, not domain analysis details.

## What Not To Build Yet

- No live Polza integration until scenario and provider contract exist.
- No autonomous LLM rate generation.
- No raw-data prompt stuffing.
- No extra agents.
- No LLM-only optimizer.

## MAS Bottom Line

The MAS should become an evidence-routing and explanation system around deterministic tools. The current shape is safe but underpowered. The next useful work is structured agent outputs and deterministic summaries, not a live LLM API.

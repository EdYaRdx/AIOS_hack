# MAS and LLM Review

Review date: 2026-08-27

## Current MAS Implementation

SOURCE-CODE FACT: current MAS files:

- `src/aios_track2/mas/schemas.py`
- `src/aios_track2/mas/tools.py`
- `src/aios_track2/mas/coordinator.py`
- `src/aios_track2/mas/llm.py`
- `src/aios_track2/mas/prompts/*.md`

The current implementation is a deterministic orchestration layer with typed traces. It is not yet a fully independent multi-agent analytical system.

## Agent Table

| Agent / Role | Current implementation | Real logic? | Tools | Missing |
|---|---|---|---|---|
| Field Coordinator | `OfflineFieldCoordinator.coordinate`; also `ToolDrivenLlmCoordinator` wrapper | Yes, orchestrates diagnostics, optimization, verification, explanation | `NumericalPlanningTools.optimize`, optional `StructuredReasoner.plan` | Real LLM client, richer comparison policy, scenario-aware planning |
| Production Planning Agent | Trace created inside `OfflineFieldCoordinator` | Thin/stub | `request_candidate_search` trace only | Production diagnostics, structured search-intent schema, per-role executable class |
| Injection / PPD Planning Agent | Trace created inside `OfflineFieldCoordinator` | Thin/stub | `review_injection_controls` trace only | Injection/pressure diagnostics, unknown-limit escalation, per-role executable class |
| Constraint / Safety Agent | `NumericalPlanningTools.diagnose` uses evaluator/constraint report | Yes, tool-backed | `evaluate_candidate` | More detailed margins, validation-profile reporting, unsupported-request rejection |
| Economics / Verification Agent | `NumericalPlanningTools.verify` checks CHDD/provenance state | Yes, but compact | `verify_economics_and_provenance` | Detailed CHDD diagnostics, comparison of alternatives, explicit final submission readiness gate |

## Current LLM Boundary

SOURCE-CODE FACT: `StructuredReasoner` is a protocol with:

```text
plan(ReasoningContext) -> CoordinatorDirective
```

The directive can select only enum actions:

- `request_diagnostics`
- `request_optimization`
- `compare_alternatives`
- `request_verification`

The wrapper requires optimization and verification to remain present. It does not accept numerical well controls.

Assessment:

- Good safety boundary.
- Good testability without network.
- Too narrow for useful agent-specific analysis.
- No concrete LLM client implementation.
- No JSON schema validation, retry, timeout, or prompt logging.

## Existing Prompts

SOURCE-CODE FACT: prompt files exist for five roles, but each is a short guardrail paragraph.

Assessment:

- Useful as role reminders.
- Insufficient as production LLM prompts.
- They do not yet include input contracts, tool schemas, output schemas, uncertainty behavior, or escalation behavior.

## Recommended Agent Contract

The LLM should produce structured intent and explanations, not final numerical controls.

Recommended local contract:

```text
AgentInput
    request_id
    scenario_id
    role
    objective
    field_state_summary
    schedule_summary
    candidate_summaries
    known_constraints
    unknown_constraints
    available_tools
    evidence_labels

AgentOutput
    request_id
    role
    decision
    search_intent
    required_tool_calls
    constraints_to_check
    evidence_used
    uncertainty
    escalation
    explanation
```

The numerical tool layer should translate `search_intent` into bounded optimizer configuration or candidate-generation requests, not directly into well rates.

## Role Prompt Contracts

### Field Coordinator

Role: coordinate the five-role workflow.

Goal: select the best auditable candidate by requesting deterministic diagnostics, optimization, constraint review, and CHDD verification.

Allowed inputs: scenario summary, candidate summaries, agent outputs, tool traces, constraint reports, CHDD summaries, provenance.

Allowed tools: diagnostics, optimization, alternative comparison, final verification.

Required output:

```json
{
  "role": "field_coordinator",
  "decision": "request_optimization | compare | accept | reject | escalate",
  "required_tool_calls": [],
  "selection_policy": "",
  "evidence_used": [],
  "uncertainty": [],
  "explanation": ""
}
```

Forbidden: invent rates, trajectories, simulator results, NPV, validation status, or modify organizer originals.

Decision policy: prefer feasible, validation-ready, provenance-clear, risk-adjusted candidates; escalate unknown organizer constraints.

Uncertainty: explicitly label predicted/mock/high-fidelity values.

Escalation: missing provider, unknown validation limits, failed CHDD, OOD threshold breach.

### Production Planning Agent

Role: analyze production-side opportunity.

Goal: propose structured production search intent.

Allowed inputs: producer state/history summaries, current schedule, constraint profile, prior evaluations.

Allowed tools: production diagnostics, candidate-search request.

Required output:

```json
{
  "role": "production_planning",
  "search_intent": {
    "producer_groups": [],
    "preferred_direction": "increase | decrease | hold | shut_review",
    "rationale": "",
    "bounds_hint": {}
  },
  "required_tool_calls": [],
  "uncertainty": [],
  "forbidden_numerical_rates_emitted": true
}
```

Forbidden: final well rates, fabricated production response, bypassing optimizer.

Decision policy: express where to search, not exact controls.

Escalation: insufficient state/history, unknown producer constraints, high OOD.

### Injection / PPD Planning Agent

Role: analyze pressure support and injection behavior.

Goal: propose structured injection/PPD search intent while respecting unknown limits.

Allowed inputs: injector state/history summaries, pressure diagnostics if available, constraints.

Allowed tools: injection diagnostics, candidate-search request, unknown-limit escalation.

Required output:

```json
{
  "role": "injection_ppd_planning",
  "search_intent": {
    "injector_groups": [],
    "pressure_support_direction": "increase | decrease | hold | unknown",
    "constraints_to_verify": [],
    "rationale": ""
  },
  "required_tool_calls": [],
  "uncertainty": []
}
```

Forbidden: invented injection limits, fabricated pressure response, exact final injection rates.

Escalation: missing pressure data, unknown injection/ramp validation limits.

### Constraint / Safety Agent

Role: enforce deterministic feasibility and audit repairs.

Goal: call deterministic constraint tools and summarize feasibility.

Allowed inputs: candidate schedule, constraint config, validation profile, repair report.

Allowed tools: `evaluate_candidate`, validation-profile inspection.

Required output:

```json
{
  "role": "constraint_safety",
  "feasible": true,
  "validation_ready": false,
  "hard_violations": [],
  "repairs": [],
  "unknown_constraints": [],
  "escalation": []
}
```

Forbidden: overriding hard reject, hiding repairs, treating unknowns as satisfied.

Decision policy: hard reject wins over economics.

### Economics / Verification Agent

Role: verify economics and provenance.

Goal: ensure official CHDD was used and value claims match trajectory provenance.

Allowed inputs: CHDD result, trajectory provenance, candidate summary, diagnostics.

Allowed tools: official CHDD evaluator, provenance verifier.

Required output:

```json
{
  "role": "economics_verification",
  "official_chdd_used": true,
  "economic_value_status": "synthetic_mock_not_model_z",
  "accepted_for_submission_claim": false,
  "diagnostics": [],
  "explanation": ""
}
```

Forbidden: fabricated NPV, predicted/mock NPV as confirmed Model Z NPV, duplicate CHDD formulas.

Decision policy: official CHDD is necessary but not sufficient for high-fidelity claim.

## Polza.ai Review

Current public documentation checked on 2026-08-27:

- API introduction: https://polza.ai/docs/api-reference/introduction
- Quickstart: https://polza.ai/docs/glavnoe/quickstart
- Chat Completions: https://polza.ai/docs/api-reference/chat/completions
- Responses: https://polza.ai/docs/api-reference/responses/create
- Models: https://polza.ai/docs/api-reference/models/list
- Models Catalog: https://polza.ai/docs/api-reference/models/catalog

Verified from docs:

- REST API is described as OpenAI-compatible.
- OpenAI SDK can be used with `base_url="https://polza.ai/api/v1"`.
- Auth uses `Authorization: Bearer <API key>`.
- Chat Completions endpoint: `POST https://polza.ai/api/v1/chat/completions`.
- Responses endpoint: `POST https://polza.ai/api/v1/responses`.
- Models endpoint: `GET https://polza.ai/api/v1/models`.
- Catalog endpoint: `GET https://polza.ai/api/v1/models/catalog`.
- Chat Completions docs include function tools and `tool_choice`.
- Chat Completions docs include structured output via `response_format.type=json_schema`, also `json_object` and grammar.
- Docs list response/error codes including 408, 429, 500, 502, 503.
- General docs mention a 600 second timeout.

Recommendation: Polza.ai is a reasonable integration target only behind a provider abstraction. Do not hard-code the MAS architecture to Polza.

## Proposed LlmClient Abstraction

```text
LlmClient
    complete_json(request: LlmRequest, schema: JsonSchema) -> LlmResult
    status() -> LlmProviderStatus

OfflineDeterministicLlmClient
    returns fixture directives for tests

PolzaLlmClient
    uses OpenAI-compatible SDK or HTTPS
    base_url from config, default https://polza.ai/api/v1
    API key from POLZA_API_KEY
```

Recommended config:

```json
{
  "llm": {
    "provider": "offline | polza",
    "model": "openai/gpt-4o",
    "base_url": "https://polza.ai/api/v1",
    "timeout_seconds": 60,
    "max_retries": 2,
    "temperature": 0,
    "structured_output": "json_schema"
  }
}
```

Operational requirements:

- API key only from environment variable, never committed.
- Timeouts and retries around 408/429/5xx.
- Rate limiting and cost accounting hooks.
- Prompt version logging.
- Request/response trace IDs with secrets redacted.
- JSON schema validation before acting on output.
- Offline fallback that keeps tests and demo deterministic.
- Provider-specific failures converted into typed MAS errors.

## What Must Stay Deterministic

- Final numerical well rates.
- Constraint evaluation and repair.
- Trajectory provider invocation.
- CHDD calculation.
- Candidate ranking.
- Schedule writing.
- Submission readiness decision.

## What LLM Can Do

- Analyze summaries.
- Propose search intent.
- Select required deterministic tools.
- Compare already scored alternatives.
- Explain uncertainty and provenance.
- Escalate missing evidence or unsupported requests.

## MAS Bottom Line

Current MAS is safe and testable but thin. It should be evolved by adding structured agent outputs and tool-mediated reasoning, not by granting LLMs direct numerical authority.

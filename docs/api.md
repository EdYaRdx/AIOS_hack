# Stable HTTP API

> **Application-registry scope.** This API document describes the frozen product endpoints, whose physical evidence route still references the earlier R1 registry. It does not register the separate final-defense CANDIDATE_SAFE local packet; see [the defense audit](defense/10_DOCUMENTATION_FINAL_AUDIT.md).

Запуск API/UI:

~~~powershell
.\\.venv\\Scripts\\aios-track2.exe serve --host 127.0.0.1 --port 8000 --output-root outputs
~~~

Swagger UI доступен по <http://127.0.0.1:8000/docs>, если FastAPI environment
его предоставляет. Ниже перечислены только project-owned stable endpoints.

## Read-only endpoints

| Method / path | Назначение | Основные поля |
|---|---|---|
| GET /api/status | readiness и H14 evidence | official CHDD, providers, artifact delivery, flags, H14 status |
| GET /api/scenarios | approved catalog | id, label, catalog_path, provider, recommended width/preset |
| GET /api/scenarios/{scenario_id} | scenario inspector | horizons, wells, initial state, provider, artifact, constraints |
| GET /api/providers | provider catalog | type, availability, sanitized detail/artifact metadata |
| GET /api/search-presets | tested search presets | preset id, width, budget/action scope |
| GET /api/llm/models | configured LLM metadata | model, route, routing mode, configured boolean |
| GET /api/runs | run history | stable summary rows |
| GET /api/runs/{run_id} | full RunResult | report, provenance, diagnostics, traces |
| GET /api/runs/{run_id}/trace | agent trace | run id and sanitized trace |
| GET /api/runs/{run_id}/schedule | generated schedule | text attachment <code>wells_schedule.inc</code> |
| GET /api/physical-verifications/capability | physical prerequisites | Docker/native/input/image capability |

Scenario ids are resolved only through the approved catalog. The browser cannot
submit arbitrary filesystem paths.

## POST /api/runs

Request fields:

~~~json
{
  "scenario": "baseline-real-initial-state-v1",
  "trajectory_provider": "team_surrogate",
  "mas_enabled": false,
  "seed": 42,
  "optimization_budget": 2,
  "search_width": 2,
  "search_preset": null,
  "search_profile": "normal",
  "llm_model": null,
  "llm_provider": null,
  "routing_mode": null
}
~~~

Important rules:

- <code>scenario</code> is an approved id or catalog filename;
- <code>optimization_budget</code> is bounded to positive integer;
- <code>search_width</code> is 1..256 and maps to existing
  <code>max_discrete_candidates</code>;
- <code>search_preset</code> is <code>benchmark_narrow</code> or
  <code>recommended_wide_16</code>;
- <code>recommended_wide_16</code> changes the tested search scope to width 16
  and <code>max_selected_wells=2</code>; it is not a width-only ablation;
- MAS OFF does not require Polza;
- MAS ON requires configured live LLM settings.

The status payload also includes <code>artifact_delivery</code>. Its checks are
relative-path, hash-aware delivery results; a required artifact is usable only
when its check is <code>ready</code>. This is separate from model fidelity.

Response is the stable JSON report described by <code>RunResult</code> /
<code>OptimizationRunReport</code>. It includes baseline/best/delta, scenario
inspector, provider provenance, replay status, top candidates, agent trace and
optimizer diagnostics. Secret values are excluded.

## Physical endpoints

### POST /api/physical-verifications

Current request:

~~~json
{
  "incumbent_id": "R1-W6-RATE195",
  "timeout_seconds": 10800
}
~~~

The endpoint accepts only identities from the approved physical-incumbent
registry: the current <code>R1-W6-RATE195</code> or historical
<code>H14-001</code>. The UI submits the current registry identity; the legacy
<code>verify-golden-physical</code> CLI remains an explicitly historical H14
compatibility command. Response is
<code>PhysicalVerificationResult</code> with status, verification level,
hashes, Official CHDD values, diagnostics and typed failure fields.

### GET /api/physical-verifications/{verification_id}

Returns a persisted physical verification result, or <code>404</code> for an
invalid/missing id.

## Error behavior

| HTTP | Code | Meaning |
|---:|---|---|
| 400 | <code>REQUEST_INVALID</code> | request schema/type/bounds invalid |
| 400 | <code>LLM_CONFIGURATION_ERROR</code> | MAS ON configuration unavailable |
| 404 | <code>SCENARIO_NOT_FOUND</code> | path/id is outside approved catalog |
| 404 | <code>RUN_NOT_FOUND</code> | unknown or unsafe run id |
| 422 | <code>LLM_OUTPUT_INVALID</code> | planner structured output invalid |
| 503 | <code>PROVIDER_UNAVAILABLE</code> | trajectory provider unavailable |
| 503 | <code>LLM_PROVIDER_UNAVAILABLE</code> | external LLM unavailable |
| 4xx | <code>RUN_FAILED</code> | sanitized unexpected run failure |

Errors do not include API keys, arbitrary absolute paths or raw exception
payloads.

## Security

The API serves non-secret model/provider metadata only. <code>POLZA_API_KEY</code>
is read at the config boundary and is never returned in HTML, JS, reports,
trace, history or error response.

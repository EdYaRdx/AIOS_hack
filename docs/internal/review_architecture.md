# Architecture Review

Review date: 2026-08-27

## Current End-to-End Flow

SOURCE-CODE FACT:

```text
Candidate(ControlSchedule)
    |
    v
CandidateEvaluator
    |
    +-- ConstraintEngine.evaluate_and_repair
    |       +-- hard reject stops evaluation before provider call
    |       +-- repair returns visible RepairOperation records
    |       +-- unknown organizer limits make validation_ready=false
    |
    v
TrajectoryProvider.predict(FieldState, repaired ControlSchedule)
    |
    +-- SyntheticDeclineProvider for tests/demo
    +-- EnsembleTrajectoryProvider when fitted
    +-- UnavailableModelZTruthEngine fails closed
    |
    v
OfficialChddAdapter.records_from_trajectory
    |
    v
official organizer chdd_model.compute_calculation
    |
    v
CandidateEvaluation
    |
    +-- predicted_chdd_m
    +-- risk_adjusted_score
    +-- economic_value_status
    +-- trajectory/provider provenance
    +-- constraint report and repairs
```

## ASCII Architecture Diagram

```text
                  AGENTS / MAS
        +--------------------------------+
        | OfflineFieldCoordinator        |
        | ToolDrivenLlmCoordinator       |
        | ToolTrace / typed summaries    |
        +----------------+---------------+
                         |
                         v
                NumericalPlanningTools
                         |
                         v
        +----------------+---------------+
        | BeamSearchOptimizer            |
        | HierarchicalCandidateGenerator |
        | DifferentialEvolution utility  |
        +----------------+---------------+
                         |
                         v
        +----------------+---------------+
        | CandidateEvaluator             |
        +---+-------------------+--------+
            |                   |
            v                   v
   ConstraintEngine       TrajectoryProvider
 hard/repaired/unknown     synthetic mock
                            fitted surrogate
                            blocked truth engine
                                |
                                v
                         Trajectory
                                |
                                v
                    OfficialChddAdapter
                                |
                                v
                    Organizer CHDD Python
                                |
                                v
                    CandidateEvaluation
                                |
                                v
                 schedule/report/API output
```

## Domain

Status: READY for current integration boundary, PARTIALLY READY for full Model Z runtime.

Strengths:

- Typed dataclasses are simple, immutable, and enforce useful invariants.
- Provenance is first-class and prevents accidental mock/predicted claims from looking verified.
- `ControlSchedule`, `Trajectory`, and `CandidateEvaluation` are clear enough for deterministic tests.

Weaknesses:

- The domain does not yet encode a full runtime scenario, validation profile, horizon, objective, model version, or submission package.
- Units are implied by field names and CHDD adapter assumptions rather than enforced as a formal schema.
- Trajectory uncertainty metadata is an untyped mapping, which is flexible but easy for teammate providers to mis-populate.

## Model Z IO

Status: PARTIALLY READY.

Strengths:

- Parser and writer are separated.
- Parser reads only a supported schedule subset and leaves unsupported deck physics untouched.
- Writer is conservative and includes provenance comments.
- Inspection values are reproduced on this machine.

Risks:

- Parser support is intentionally narrow: `WELSPECS`, `DATES`, `WCONPROD`, `WCONINJE`, `WELOPEN`; unsupported deck semantics remain outside the typed schedule.
- Writer emits a supported include subset, but no final organizer validation or unchanged simulator run proves generated schedules are accepted by the full Model Z stack.
- Round-trip tests cover supported controls, not full deck semantics.

## Constraints

Status: PARTIALLY READY.

Strengths:

- Hard reject, repair, warning/unknown concepts exist.
- Unknown/unconfigured limits do not get silently treated as satisfied.
- Repairs are auditable through `RepairOperation`.
- Hard reject occurs before provider invocation in tests.

Risks:

- Default injection limit and ramp limit are unknown.
- Constraint config is not yet a full organizer validation contract.
- Repair policy is simple clipping; it is visible, but not necessarily physically optimal or sufficient for final schedule validation.

## CHDD

Status: READY as an adapter boundary, PARTIALLY READY as a complete official package test story.

Strengths:

- Project code delegates formulas to organizer `chdd_model.py`.
- Adapter maps explicit monthly quantities to official required columns.
- Official methodology subset passed on this machine.
- The economic value status separates official calculation authority from input trajectory provenance.

Risks:

- CHDD input-selection test in organizer package cannot collect due to filename encoding mismatch.
- The adapter depends on trajectory providers supplying monthly quantities correctly; it does not infer physics from rates.

## CandidateEvaluator

Status: READY as the central numerical boundary.

Strengths:

- This is the right place for deterministic gating and scoring.
- Failure states are represented as `REJECTED` or `FAILED` rather than uncaught path leakage.
- Risk score, CHDD, provider provenance, and constraint report are packaged together.

Risks:

- All provider/CHDD exceptions are collapsed to a string error; this is safe but coarse for production debugging.
- Risk penalties default to zero, so risk infrastructure exists but is not active unless configured.
- No evaluation cache or duplicate schedule hashing exists at evaluator level.

## Optimizer

Status: PARTIALLY READY.

Strengths:

- Optimizer depends on `CandidateEvaluator`, not on a model architecture.
- Hierarchical generator has upper stop/conversion, regional scaling, and lower per-well latest-step correction.
- Beam search is deterministic and tested.
- Differential Evolution is deterministic and tested as a utility.

Weaknesses:

- Candidate generation is still simplistic.
- Regional/discrete/per-well separation exists, but only as a small neighbor generator.
- DE is not integrated into an `optimize --scenario` workflow or continuous lower-level solve.
- Evaluation budgets, deduplication across iterations, early stopping, and cache policy are minimal.
- No real Model Z performance evidence exists.

## TrajectoryProvider

Status: PARTIALLY READY for teammate integration.

Strengths:

- The core dependency is small: `predict(state, schedule) -> Trajectory`, plus `status()`.
- Synthetic, predicted, and unavailable truth providers share the boundary.
- Optimizer/evaluator do not know PyTorch, GNN, transformer, or training-loop details.

Gaps to freeze:

- Required target variables and units.
- Required metadata keys for uncertainty/OOD/trust/model/dataset versions.
- Error taxonomy for unavailable model, invalid schema, OOD refusal, and internal failure.
- Batch prediction contract for optimization speed.
- Deterministic version/provenance fields.

## MAS

Status: PARTIALLY READY, mostly orchestration skeleton.

Strengths:

- Free-form LLM text cannot mutate controls.
- Tool traces are structured and auditable.
- Offline deterministic mode is testable without credentials.
- Optional LLM wrapper can only select high-level actions and must preserve optimization and verification.

Weaknesses:

- Production and Injection/PPD agents are currently trace-only placeholders.
- There are not separate executable agent classes per role.
- Existing prompts are guardrail fragments, not full prompt contracts.
- No real LLM client, retries, JSON schema validation, model config, or prompt/version logging exists.

## API/UI

Status: PARTIALLY READY.

Strengths:

- Local stdlib server exposes `/api/status` and `/api/demo`.
- UI clearly warns that demo values are synthetic/mock.
- Good enough for smoke and demonstration.

Weaknesses:

- No scenario selection, real optimization command, artifact package, run history, logs, or comparison workflow.
- No authentication or production server concerns, which is fine for current local scope.

## Testing

Status: READY for current synthetic path, PARTIALLY READY for integration readiness.

Strengths:

- Tests cover domain invariants, parser/writer, constraints, CHDD adapter, optimizer, MAS, surrogate provider, active learning, API.
- A deterministic synthetic E2E path exists.
- Hard reject before provider call is tested.

Missing:

- A deterministic full offline acceptance test using an explicit StubTrajectoryProvider with known best candidate and schedule parse-back.
- Scenario-object acceptance test.
- Real surrogate contract conformance tests.
- Provider metadata schema tests.
- End-to-end `optimize --scenario <config>` test.

## Specific Questions

1. Actual numerical core today: `CandidateEvaluator` plus `ConstraintEngine`, `TrajectoryProvider`, `OfficialChddAdapter`, `HierarchicalCandidateGenerator`, and `BeamSearchOptimizer`.

2. Candidate to CHDD: candidate schedule is repaired/checked; hard rejects stop; repaired schedule goes to provider; trajectory maps to official CHDD records; official CHDD computes total; risk penalty creates score.

3. Runs without trained surrogate: tests, CLI status, Model Z inspection, synthetic demo, API status/demo, EXP-001, CHDD adapter, constraints, optimizer on synthetic provider, MAS offline.

4. TrajectoryProvider isolation: mostly yes; no model-specific leakage into optimizer/evaluator, but metadata/units/batch contract need formal freezing.

5. ML teammate must provide: a provider implementing `predict` and `status`, model/checkpoint loading config, exact input feature expectations if needed internally, outputs as `Trajectory`, metadata for uncertainty/OOD/trust/model/dataset versions, tests against a fixed fixture, and clear failure behavior.

6. MAS real vs placeholder: Field Coordinator, Constraint/Safety, and Economics/Verification have real tool-backed behavior; Production Planning and Injection/PPD are trace-only intent placeholders today.

7. Current MAS is primarily an orchestration skeleton with auditable role traces, not a fully analytical multi-agent workflow.

8. LLM should handle search intent, diagnostics narration, tool choice, comparison, uncertainty/escalation explanation. Deterministic code must keep rates, constraints, provider prediction, CHDD, ranking, and schedule writing.

9. Polza.ai is reasonable if wrapped behind `LlmClient`, because docs show OpenAI-compatible API, Chat Completions, Responses, tools, JSON schema output, and model catalog.

10. Still verify for Polza.ai: account access, final model IDs/costs, rate limits by account/model, structured output behavior per selected model, tool-call compatibility, streaming behavior, data retention/privacy, timeout/retry semantics in practice.

11. Structured outputs: Field Coordinator returns directives and selected tool sequence; Production returns search intent; Injection/PPD returns pressure-support/injection intent; Constraint/Safety returns feasibility findings and required deterministic checks; Economics returns CHDD/provenance verification.

12. Prompts needed: one full contract per role with role, goal, inputs, tools, output schema, forbidden actions, decision policy, uncertainty, escalation, explanation.

13. LLM agents should not propose concrete rates. They should propose search intent because rates are numerical decisions that must be constraint-checked, reproducible, and scored through provider plus official CHDD.

14. Missing offline E2E test: explicit known-output StubTrajectoryProvider, scenario object, optimizer expected winner, schedule writer parse-back, provider-call count for hard rejects, provenance assertions.

15. Missing for stub -> real surrogate: formal provider package interface, config loading, model artifact path, metadata schema, batch prediction, fixture tests, versioning, dependency isolation.

16. Missing for synthetic demo -> actual scenario: `OptimizationScenario`, `optimize --scenario`, Model Z initial state/schedule adapter, real provider selection, full constraints, artifact packaging.

17. Do not change: official CHDD authority, immutable organizer originals, no MARL critical path, trajectory-not-NPV surrogate boundary, fail-closed Model Z truth engine, visible constraint repairs.

18. Highest-risk issues: no verified Model Z labels/simulator; MAS roles overstated compared with implementation; no scenario/runtime layer for real optimization.

19. Smallest high-leverage next phase: formalize `OptimizationScenario` plus deterministic StubTrajectoryProvider acceptance test and provider metadata contract.

20. Technical lead sequence: freeze provider/scenario contracts; add stub E2E acceptance; add `optimize --scenario` using stub/synthetic; add provider conformance tests; integrate teammate provider behind config; run offline regression; then tune constraints/risk/optimizer with verified labels only.

# Integration Readiness Review

Review date: 2026-08-27

Statuses: READY, PARTIALLY READY, NOT READY, BLOCKED.

## Summary Matrix

| Area | Status | Reason |
|---|---|---|
| Governance / ADR alignment | READY | Accepted ADRs exist and implementation mostly follows them |
| Local environment | PARTIALLY READY | Native `.venv` works; Docker daemon unavailable |
| Domain contracts | PARTIALLY READY | Good core dataclasses; missing scenario and typed provider metadata |
| Model Z schedule IO | PARTIALLY READY | Parser/writer work for supported subset; no final validation |
| Constraints | PARTIALLY READY | Engine works; organizer limits incomplete |
| Official CHDD | READY | Adapter and subset regression work; one organizer test blocked by filename |
| Candidate evaluation | READY | Correct central boundary exists |
| Optimizer | PARTIALLY READY | Beam/hierarchy works; real scenario and DE integration missing |
| Surrogate interface | PARTIALLY READY | Provider protocol exists; formal conformance package missing |
| Real surrogate | NOT READY | No teammate model/checkpoint integrated |
| High-fidelity Model Z | BLOCKED | No verified unchanged-deck simulator |
| Active learning | BLOCKED | Interface exists; real labels blocked |
| MAS | PARTIALLY READY | Safe orchestration skeleton; two roles thin |
| LLM integration | NOT READY | Abstraction exists only as protocol, no client |
| API/UI | PARTIALLY READY | Local status/demo only |
| Submission runtime | NOT READY | No verified schedule/NPV/scenario packaging |

## Surrogate Integration Readiness

Status: PARTIALLY READY.

Already good:

- Core uses `TrajectoryProvider`.
- Optimizer/evaluator are independent of ML architecture.
- Synthetic and surrogate providers share the same conceptual interface.
- Provenance and metadata can carry predicted/unverified status.

Missing before teammate plug-in:

- Formal provider conformance tests.
- Required output variables and units.
- Required metadata keys:
  - `ensemble_disagreement`
  - `ood_score`
  - `ood_threshold`
  - `trust_region_distance`
  - `model_version`
  - `dataset_version`
  - `feature_schema_version`
- Batch prediction contract for optimizer speed.
- Config format for provider selection and artifact paths.
- Typed errors for unavailable checkpoint, schema mismatch, OOD refusal, and internal failure.

What ML teammate must provide:

- Python implementation behind `TrajectoryProvider`.
- Model artifact/checkpoint loading path.
- Fixture test proving deterministic output shape and metadata.
- Clear expected input assumptions from `FieldState` and `ControlSchedule`.
- `Trajectory` output with explicit monthly quantities compatible with CHDD.
- Version/provenance metadata.
- Dependency list that does not leak training internals into core runtime.

## Scenario/Input Readiness

Status: NOT READY.

Missing:

- `OptimizationScenario` runtime object.
- `aios-track2 optimize --scenario <config>`.
- Scenario parser that binds initial state, base schedule, provider config, constraints, optimizer config, objective, output paths, provenance.
- Separation between synthetic demo config and real Model Z optimization config.
- Scenario-level run report.

Recommended minimal scenario contract:

```text
OptimizationScenario
    scenario_id
    initial_state
    initial_schedule
    constraints
    optimization_horizon
    trajectory_provider_config
    optimizer_config
    risk_config
    objective
    output_policy
    provenance
```

## Constraints Readiness

Status: PARTIALLY READY.

Already good:

- Unknown limits are represented honestly.
- Repairs are visible.
- Hard rejects gate provider calls.

Missing:

- Full organizer validation contract.
- Constraint source labels: organizer, project default, synthetic demo, assumption.
- More complete schedule validation for generated include files.
- Final `validation_ready` gate tied to real organizer requirements.

## Optimizer Readiness

Status: PARTIALLY READY.

Already good:

- Works with evaluator boundary.
- Hierarchical neighbor generation exists.
- Deterministic beam search works.
- DE utility works.

Missing:

- Real scenario-level optimization command.
- Evaluation budget config and reporting.
- Cache/deduplication across candidate schedules.
- Early stopping policy.
- DE integration for continuous controls.
- Real Model Z surrogate performance evidence.

## MAS Readiness

Status: PARTIALLY READY.

Already good:

- Offline mode is deterministic.
- Tool traces are auditable.
- LLM cannot emit numerical controls through current typed wrapper.
- Field coordinator actually orchestrates tools.

Missing:

- Full per-agent structured outputs.
- Real production/injection analytical logic.
- Concrete LLM client.
- Prompt contracts and JSON schema validation.
- Offline fixtures for each role.
- Unsupported-request rejection paths.

## UI/API Readiness

Status: PARTIALLY READY.

Already good:

- Local HTTP server runs.
- `/api/status` and demo endpoint work.
- CLI supports status, inspect, demo, serve.

Missing:

- Scenario selection.
- Optimization run endpoint.
- Run history/artifact view.
- Constraint and provenance panels.
- Final schedule export workflow.
- LLM trace view.

## Submission/Runtime Readiness

Status: NOT READY.

Ready:

- Source code.
- Tests.
- Documentation.
- Local demo.
- Dockerfile recipe, not daemon-verified here.

Not ready:

- Verified `wells_schedule.inc`.
- Confirmed Model Z NPV.
- Trained/validated Model Z surrogate.
- Complete organizer constraints.
- Reproducible high-fidelity Model Z validation.
- Full competition runtime command.

## Completely Offline E2E Test Gap

Current tests cover many pieces, but the missing high-value acceptance test is:

```text
OptimizationScenario
    -> OfflineFieldCoordinator
    -> BeamSearchOptimizer
    -> ConstraintEngine
    -> KnownStubTrajectoryProvider
    -> OfficialChddAdapter
    -> selected Candidate
    -> ModelZScheduleWriter
    -> ModelZScheduleParser parses generated include subset
```

It should prove:

- hard reject before provider call;
- repairs audited;
- provider provenance survives;
- official CHDD used;
- known best candidate selected;
- MAS trace generated;
- schedule output readable;
- no real surrogate required.

## Integration Readiness Bottom Line

The core system is close to integration-ready at the architectural boundary level, but not yet at runtime-package level. The most important missing layer is a scenario contract plus offline acceptance test that can later swap `KnownStubTrajectoryProvider` for the teammate real surrogate without rewriting MAS, optimizer, constraints, or CHDD.

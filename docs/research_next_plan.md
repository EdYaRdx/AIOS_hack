# Research: Next Development Plan

Review date: 2026-08-27

## Five Biggest Technical Risks

1. BLOCKED: no verified Model Z simulator or trajectory labels.
   - Impact: no real surrogate validation, no confirmed NPV.

2. Missing scenario runtime.
   - Impact: teammate model has no stable production entry point.

3. Under-specified `TrajectoryProvider` contract.
   - Impact: integration may require rewrites when the model arrives.

4. Parser/writer semantic gaps.
   - Impact: final schedule may lose same-date command semantics such as `SHUT` ordering.

5. MAS overclaim risk.
   - Impact: five roles exist, but two are currently placeholders; live LLM could add noise without improving optimization.

Bonus hygiene risk:

- Tracked `build/lib` can lead contributors to edit built output instead of `src`.

## P0 - Establish Correct Integration Architecture

1. Freeze provider contract.
   - Evidence: core already depends on `TrajectoryProvider`.
   - Observation: metadata/units/errors are under-specified.
   - Implication: teammate integration is risky without formal contract.
   - Recommendation: add contract docs and conformance tests.
   - Confidence: high.

2. Add `OptimizationScenario`.
   - Evidence: no scenario object or `optimize --scenario`.
   - Observation: demo is hard-coded synthetic flow.
   - Implication: real runtime is missing.
   - Recommendation: scenario dataclass plus JSON loader.
   - Confidence: high.

3. Add `KnownStubTrajectoryProvider`.
   - Evidence: tests use synthetic provider, but no known-best acceptance fixture.
   - Observation: synthetic provider encodes a fake decline model.
   - Implication: acceptance tests can accidentally depend on mock physics.
   - Recommendation: explicit known-output stub for E2E tests.
   - Confidence: high.

4. Add offline E2E acceptance.
   - Evidence: component tests exist, but no full scenario parse/write acceptance.
   - Observation: integration readiness depends on whole path.
   - Implication: teammate model integration could break hidden seams.
   - Recommendation: scenario -> MAS -> optimizer -> constraints -> stub -> CHDD -> writer -> parse-back.
   - Confidence: high.

5. Add source-tree hygiene guard.
   - Evidence: `build/lib` tracked and IDE currently points there.
   - Observation: duplicate source trees are dangerous.
   - Implication: edits can land in wrong tree.
   - Recommendation: document and later remove/guard tracked build output.
   - Confidence: high.

## P1 - Required Before Real Surrogate and LLM Runtime

1. Provider selection config:
   - `known_stub`
   - `synthetic_mock`
   - `surrogate`
   - `model_z_truth_unavailable`

2. Candidate caching and schedule hashing:
   - Prevent duplicate provider/CHDD calls.
   - Report budgets and cache hits.

3. Plateau-aware optimizer:
   - Sparse windows and events.
   - Regional allocation.
   - Lower-level bounded DE on selected active set.

4. Parser/writer semantic upgrade:
   - Preserve same-date command order or overwritten-command audit.
   - Add tests for raw `SHUT` rows.

5. Structured MAS role outputs:
   - Move production/injection logic out of coordinator trace stubs.
   - Add deterministic summary tools.

6. `LlmClient` abstraction:
   - Offline default first.
   - Polza or other provider later.
   - JSON schema validation mandatory.

## P2 - Needs Real Surrogate / Trajectory Evidence Before Tuning

1. Risk penalty calibration.
2. Graph-conditioning decision.
3. Hydrodynamic region refinement.
4. Injection pressure-support strategy.
5. Optimizer budget tuning.
6. Active learning candidate selection.
7. Surrogate OOD threshold policy.

## P3 - Optional Competition Enhancements

1. Rich UI for scenario run comparison.
2. LLM narrative reports for judges.
3. Alternative optimizer benchmarks.
4. MARL research only after verified cheap environment exists.
5. Model ensemble comparison dashboard.

## Smallest Phase Sequence To Competition Readiness

Phase 1: Integration harness.

- Provider contract.
- Scenario object.
- Known stub provider.
- Offline E2E acceptance.
- `optimize --scenario` for stub/synthetic.

Phase 2: Runtime hardening.

- Candidate cache.
- Artifact manifest.
- Schedule parse-back.
- Constraint source labels.
- Parser same-date command audit.

Phase 3: Teammate surrogate plug-in.

- Add provider adapter behind config.
- Run conformance tests.
- Run scenario smoke.
- Record model/dataset/provenance metadata.

Phase 4: Search improvement.

- Plateau-aware sparse events.
- Regional allocation.
- Lower-level DE for selected windows.
- Budget and early stopping.

Phase 5: MAS upgrade.

- Structured agent outputs.
- Deterministic summary tools.
- Offline LLM fixtures.
- Optional Polza-backed `LlmClient`.

Phase 6: Evidence-based tuning.

- Risk calibration.
- Graph/region evaluation.
- Surrogate uncertainty policy.
- Final validation once high-fidelity path exists.

## What Not To Implement Yet

- Live Polza.ai integration.
- MARL.
- New GNN/FNO/PINO architecture.
- Direct neural NPV scorer.
- Full optimizer rewrite.
- LLM-generated rates.
- Unverified final schedule claims.
- Modifications to organizer originals.

## Recommended Next Implementation Prompt

```text
Implement only P0 integration harness:

Read AGENTS.md and Accepted ADRs first.
Do not modify organizer originals, official CHDD formulas, or MAS numerical authority.

Add:
1. formal TrajectoryProvider contract docs/tests;
2. KnownStubTrajectoryProvider;
3. OptimizationScenario dataclass and JSON loader;
4. `aios-track2 optimize --scenario <config>` supporting known_stub and synthetic_mock only;
5. one offline E2E acceptance test from scenario to schedule parse-back.

Keep outputs explicitly non-authoritative unless provider provenance is verified high fidelity.
Run full tests.
```

## Direct Answers To Main Research Questions

1. Today we have a synthetic/mock integration harness, not a Model Z optimizer.
2. It can solve interface validation and synthetic candidate ranking.
3. Model Z data gives monthly cadence, rate priors, sparse change priors, role-transition priors, and coordinate regions.
4. Historical operation implies sparse baseline-relative action search.
5. It does not prove physical limits, optimality, connectivity, or final NPV.
6. Optimizer should be event/regional/local, not flat.
7. Wells/regions should be configurable summaries with provenance.
8. Calibrate monthly cadence, proposal scales, trust-region priors, sparse-change priors now.
9. Wait for surrogate labels for risk penalties, graph value, hydrodynamic regions, injection benefit, OOD thresholds.
10. MAS should route evidence and tool calls.
11. Keep all five current roles.
12. Redesign Production and Injection/PPD first.
13. Deterministic tools: history summary, region summary, constraints, search, CHDD decomposition, parse-back.
14. Send compact scenario briefs to LLMs.
15. Never delegate rates, CHDD, constraints, provider prediction, source-of-truth claims.
16. Surrogate teammate must provide provider implementation, artifact config, trajectory outputs, metadata, tests.
17. `TrajectoryProvider` is conceptually sufficient but operationally under-specified.
18. Runtime should center on `OptimizationScenario`.
19. Freeze official CHDD, provenance, evaluator boundary, no LLM rates, immutable originals.
20. Keep horizon, constraints, providers, optimizer budgets, regions, risk, MAS/LLM provider configurable.
21. Later simplify tracked `build/lib`, trace-only MAS stubs, and hard-coded demo assumptions.
22. Biggest risks listed above.
23. Smallest robust path is the six-phase sequence in this document.

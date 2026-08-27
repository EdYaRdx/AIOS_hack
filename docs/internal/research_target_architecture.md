# Research: Target Architecture

Review date: 2026-08-27

This is the recommended architecture from the current repository state. It does not require immediate implementation in this research phase.

## Target Data / Control Flow

```text
Organizer originals
    Model Z deck/schedule
    Official CHDD package
        |
        v
Project read-only adapters
    ModelZScheduleParser
    OfficialChddAdapter
        |
        v
OptimizationScenario
    scenario_id
    initial FieldState
    baseline ControlSchedule
    horizon/window
    validation profile
    provider config
    optimizer config
    risk config
    objective
    artifact policy
        |
        v
Deterministic scenario summaries
    history priors
    region summaries
    current state summaries
    constraint profile
        |
        v
MAS layer
    Production Planning Agent -> search intent
    Injection / PPD Agent -> search intent
    Constraint / Safety Agent -> feasibility requirements
    Economics / Verification Agent -> economic diagnostics
    Field Coordinator -> optimizer request
        |
        v
Optimizer
    sparse event generator
    regional allocator
    lower-level continuous optimizer
    candidate cache / budget / dedup
        |
        v
CandidateEvaluator
    constraints / repair / hard reject
    TrajectoryProvider
    official CHDD
    risk adjustment
        |
        v
CandidateEvidence
    selected candidate
    alternatives
    risk/OOD/provenance
    CHDD decomposition
    validation readiness
        |
        v
Artifacts
    schedule include
    run report
    manifest
    MAS traces
    parse-back validation
```

## Architectural Choices To Freeze

1. Official CHDD is the only authoritative economic calculator.
2. Organizer originals remain immutable.
3. Surrogate predicts trajectories, not authoritative NPV.
4. `CandidateEvaluator` remains the central scoring boundary.
5. Hard constraints gate provider/CHDD calls.
6. Provenance is mandatory on schedules, trajectories, reports, and claims.
7. LLMs never emit final numerical well rates.
8. Offline deterministic mode remains supported.
9. Model Z high-fidelity provider fails closed until verified.
10. `src/aios_track2` is source of truth; `build/lib` should not be edited.

## What Should Remain Configurable

- Scenario horizon and start date.
- Baseline schedule selection.
- Constraint profile and source labels.
- Provider type and artifact paths.
- Optimizer budget, beam width, event window size, DE budget.
- Region definitions.
- Historical trust-region strength.
- Risk penalty weights, but only after calibration.
- MAS mode: offline or LLM-backed.
- LLM provider/model/timeouts.
- Artifact output root.

## Optimizer Organization For 103 Wells

Evidence:

- DATA OBSERVATION: 103 wells, 370 monthly supported steps.
- DATA OBSERVATION: 98.69 percent of same-mode monthly rows have zero rate delta.
- DATA OBSERVATION: producer p95 rate 70, injector p95 175.
- SOURCE-CODE FACT: current generator mutates latest step, scales regions, and stops/converts wells.

Observation:

- Full flat optimization is too large and ignores sparse history.
- Current generator is a proof of concept, not enough for real 103-well optimization.

Implication:

- Search should be baseline-relative and sparse.
- Continuous lower-level search should operate on a small active set per iteration.

Recommendation:

Use a three-layer optimizer:

1. Event layer:
   - select windows;
   - choose wells/regions;
   - propose start/stop/conversion/change events.

2. Regional allocation layer:
   - scale producer/injector groups;
   - balance candidate region changes;
   - enforce known validation profile.

3. Lower-level continuous layer:
   - DE/CMA-like bounded optimization for selected wells/windows only;
   - smoothing and repair after proposal;
   - candidate cache and budget accounting.

Confidence / missing evidence:

- High confidence on sparse baseline-relative need.
- Medium confidence on exact optimizer choice until real surrogate latency/quality is known.

## Wells and Regions

Evidence:

- DATA OBSERVATION: region size 20 creates 18 occupied coordinate cells.
- DATA OBSERVATION: kNN k=4 median distance about 7.81 grid units.
- DATA OBSERVATION: duplicate coordinate `11,7` for wells `27` and `28`.

Observation:

- Grid/kNN regions are useful deterministic summaries.
- They are not confirmed reservoir connectivity.

Implication:

- Regions should be proposal units and LLM summaries, not physical truth.

Recommendation:

- Region provider interface:
  - `grid_region`;
  - `knn_region`;
  - `manual_region`;
  - future `surrogate_learned_region`.
- Always label region provenance.
- Allow a well to belong to multiple summaries if needed.

Confidence / missing evidence:

- Medium. Coordinates are real, hydrodynamic meaning unknown.

## Runtime Scenario Architecture

Recommended object:

```text
OptimizationScenario
    scenario_id: str
    source: provenance/source labels
    initial_state: FieldState
    baseline_schedule: ControlSchedule
    optimization_window: start date + months
    constraints: ConstraintConfig + validation profile
    provider: ProviderConfig
    optimizer: OptimizerConfig
    risk: RiskConfig
    mas: MasConfig
    objective: maximize_official_chdd
    output: artifact policy
```

Recommendation:

- Add JSON scenario loader.
- Add `aios-track2 optimize --scenario <config>`.
- First support `known_stub` and `synthetic_mock`.
- Later support teammate surrogate provider.

Confidence:

- High. This is the missing integration layer.

## Surrogate Contract

Current boundary:

```text
TrajectoryProvider.predict(FieldState, ControlSchedule) -> Trajectory
```

Assessment:

- Sufficient conceptually.
- Under-specified operationally.

Required contract additions:

- Units and time resolution.
- Required trajectory variables:
  - `wlpr`
  - `womr`
  - `wwir`
  - `bhp`
  - `thp`
  - `monthly_liquid`
  - `monthly_oil`
  - `monthly_injection`
  - `weff`
- Required metadata:
  - `provider_name`
  - `model_version`
  - `dataset_version`
  - `feature_schema_version`
  - `ensemble_disagreement`
  - `ood_score`
  - `ood_threshold`
  - `trust_region_distance`
  - `warnings`
- Typed errors:
  - unavailable model;
  - invalid state/schedule schema;
  - unsupported horizon;
  - OOD refusal;
  - internal prediction failure.
- Optional batch API:
  - `predict_batch(state, schedules) -> tuple[Trajectory, ...]`.

Recommendation:

- Keep normalization/model internals owned by teammate provider.
- Core owns only typed inputs, typed outputs, provenance, and contract tests.

Confidence:

- High.

## CHDD / Economics Design

Evidence:

- OFFICIAL CHDD FACT: oil drives revenue; liquid/injection drive costs.
- EXPERIMENTAL RESULT: higher oil at same liquid strongly improves CHDD; extra liquid or injection without physics benefit lowers CHDD; front-loaded oil is better than delayed oil.

Observation:

- CHDD is deterministic but not self-explanatory in current candidate summary.

Implication:

- Optimizer/MAS need economic diagnostics, not a replacement model.

Recommendation:

- Add economic decomposition tools:
  - oil contribution;
  - liquid cost;
  - injection cost;
  - timing effect;
  - event/capex flags if exposed by official diagnostics.

Confidence:

- High for diagnostic value.

## Existing Parts To Simplify or Remove Later

Do not remove in this research phase, but consider:

1. Tracked `build/lib`.
   - Risk: duplicate source tree and IDE confusion.
   - Recommendation: remove from version control or enforce generated status.

2. Baseline ridge provider as default mental model.
   - Risk: teammate model may be very different.
   - Recommendation: keep as baseline/test provider, not target architecture.

3. Trace-only MAS roles inside coordinator.
   - Risk: role claims exceed implementation.
   - Recommendation: replace with role outputs once scenario summaries exist.

4. Hard-coded synthetic demo path.
   - Risk: demo becomes mistaken for runtime architecture.
   - Recommendation: keep demo, but move real runs to scenario command.

## Target Architecture Bottom Line

The right next architecture is not a bigger model or more agents. It is a scenario-driven, provider-contract-driven optimization runtime with deterministic tools and LLMs restricted to structured reasoning over evidence.

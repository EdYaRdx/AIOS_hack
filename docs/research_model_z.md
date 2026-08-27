# Research: Model Z Data and Economics

Review date: 2026-08-27

Analysis script: `experiments/research_model_z_analysis.py`

Generated output: `outputs/analysis/research_model_z_analysis.json`

Important limit: this report analyzes supported schedule-control data and official CHDD economic behavior. It does not validate reservoir physics.

## Model Z Data Observations

DATA OBSERVATION:

- Declared wells: 103.
- Supported parsed schedule steps: 370.
- Schedule range: 1994-11-01 to 2025-08-01.
- Date gaps are monthly: p50 31 days, min 28, max 31.
- Producer control rows: 21,978.
- Injector control rows: 9,352.
- Parsed controls per step: mean 84.7, p50 88, p90 103.

Implication:

- The natural decision grid is monthly, not daily, unless a future simulator/organizer requirement says otherwise.
- A flat `103 wells x 370 months` final-control search is too large.

Recommendation:

- Use monthly horizons for scenario optimization.
- Optimize deltas or blocks relative to a baseline schedule, not every well-month rate independently.

Confidence / missing evidence:

- High confidence for schedule chronology.
- Unknown whether final optimization horizon starts from 2025-08-01 or another organizer-defined state.

## Historical Control Ranges

DATA OBSERVATION:

Nonzero producer liquid-rate quantiles:

- min 5
- p50 25
- p90 55
- p95 70
- max 110
- mean 29.1

Nonzero injector-rate quantiles:

- min 10
- p50 30
- p90 145
- p95 175
- max 365
- mean 58.6

Observation:

- Historical producer controls are low relative to the official CHDD producer liquid-rate cap of 500.
- Historical injection has a much wider upper tail than production and reaches 365 in parsed schedule rows.

Implication:

- Historical ranges are useful priors and trust-region starting points.
- They must not become hard physical/organizer limits.

Recommendation:

- Initialize producer local search around historical p50/p90/p95.
- Initialize injection search with asymmetric wider bounds and extra validation warnings.
- Keep configured hard constraints separate from history-derived priors.

Confidence / missing evidence:

- High confidence for parsed supported controls.
- Missing evidence: real pressure/reservoir response and complete organizer validation limits.

## Intervention Sparsity

DATA OBSERVATION:

- Same-mode consecutive control pairs: 31,197.
- Zero same-mode rate deltas: 30,788.
- Changed same-mode deltas: 409.
- Zero-delta fraction: 98.69 percent.
- Producer same-mode delta p95: 0, max 35.
- Injector same-mode delta p95: 0, max 285.

Observation:

- The schedule repeats controls monthly, but actual changes are sparse.
- Most rows are carry-forward-like restatements, not meaningful monthly decisions.

Implication:

- The optimizer should not mutate every well every month.
- Search should operate on sparse interventions, plateaus, and selected windows.

Recommendation:

- Represent actions as sparse change events over a baseline schedule.
- Add plateau-aware candidate generation:
  - change rate for a selected well/region over a window;
  - start/stop/conversion events only where supported;
  - lower-level smoothing/repair after sparse proposal.

Confidence / missing evidence:

- High confidence for historical control sparsity.
- Historical sparsity does not prove optimal future sparsity, but it is a strong search prior.

## Role Patterns

DATA OBSERVATION:

- Observed role classes:
  - producer only: 62 wells
  - injector only: 11 wells
  - both producer and injector: 30 wells
- Active mode transitions in parsed supported controls:
  - producer -> producer: 21,886
  - injector -> injector: 9,311
  - producer -> injector: 30

Observation:

- Producer-to-injector conversion exists historically.
- Injector-to-producer transitions are not observed in parsed supported controls.

Implication:

- Conversion should remain an upper-level sparse action, not a routine lower-level rate tweak.
- The lack of injector-to-producer history is not proof it is forbidden unless organizer rules say so.

Recommendation:

- Keep producer-to-injector conversion configurable and constraint-gated.
- Do not enable arbitrary role flipping by default.
- Add a role-transition prior table from history, clearly labeled as prior, not constraint.

Confidence / missing evidence:

- Medium-high for supported parsed controls.
- Missing evidence: full simulator validity for conversions and organizer validation rules.

## Shut / Parser Semantics

DATA OBSERVATION:

- Raw schedule contains 30 `'SHUT'` rows.
- Raw schedule contains no `WELOPEN` keyword.
- Current parsed `mode_control_counts` contains no final `shut` rows.

SOURCE-CODE FACT:

- `ModelZScheduleParser` stores at most one control per well/date.
- If a later supported control for the same well/date appears, it overwrites an earlier one.

Observation:

- Current parser collapses same-date per-well command sequences.
- Some raw `SHUT` semantics may be lost in the typed schedule.

Implication:

- Parser is sufficient for current smoke statistics but not a fully faithful schedule semantics engine.
- Final schedule generation/validation needs better event semantics or an explicit supported-subset statement.

Recommendation:

- P1: preserve per-date command order or record overwritten commands as audit metadata.
- Add parser test for same-date `SHUT` followed by another control.
- Do not claim full schedule semantic fidelity until this is fixed.

Confidence / missing evidence:

- High confidence from raw count and source behavior.
- Need targeted parser test to prove exact overwrite cases.

## Spatial Organization

DATA OBSERVATION:

- Coordinate extent: available from WELSPECS `i/j` grid positions.
- Region size 20 creates 18 occupied cells.
- Region occupancy p50 5.5 wells, p90 9 wells, max 10 wells.
- kNN k=4 graph has median edge distance about 7.81 grid units.
- One duplicate coordinate exists: coordinate `11,7` has wells `27` and `28`.

Observation:

- Simple grid regions create manageable groups for regional search.
- kNN graph has at least one zero-distance edge due duplicate coordinates.

Implication:

- Spatial features can provide deterministic summaries and region candidates.
- Spatial proximity is not hydrodynamic connectivity.
- Duplicate coordinates need handling in graph features and LLM summaries.

Recommendation:

- Use coordinates for deterministic region priors and summaries.
- Keep graph conditioning optional until surrogate evidence proves value.
- Add duplicate-coordinate handling and reporting.
- Let region definitions be configurable: grid cell, kNN community, or teammate-provided reservoir regions.

Confidence / missing evidence:

- High confidence for coordinate observations.
- Low confidence that these regions are physically optimal.

## Economic Sensitivity

EXPERIMENTAL RESULT:

Synthetic trajectories scored through official CHDD version `7.0.2-negative-row-filter`:

- Base case, 24 months, liquid 100, oil 30: CHDD 124.41 M.
- Higher oil 40 with same liquid 100: +43.69 M vs base.
- Higher liquid 130 with same oil 30: -1.57 M vs base.
- Add injection 100 with no physics benefit: -3.00 M vs base.
- Same total oil front-loaded in year 1 vs delayed to year 2: +11.69 M.

Observation:

- CHDD strongly rewards oil volume.
- Extra liquid and injection are costs unless they produce reservoir benefit through the trajectory provider.
- Timing matters through discounting and event/economic accounting.

Implication:

- Economics/Verification should expose oil, liquid, injection, timing, and provenance contributions.
- Optimizer should not maximize injection or liquid rates directly; it should search for physical trajectories where injection improves later oil enough to pay for itself.

Recommendation:

- Add candidate diagnostics:
  - oil uplift;
  - liquid burden;
  - injection cost;
  - timing/front-loading;
  - CHDD delta decomposition.
- Keep economic sensitivity tools separate from reservoir prediction.

Confidence / missing evidence:

- High confidence for official CHDD behavior on synthetic inputs.
- No reservoir-physics conclusion should be drawn.

## What History Tells Us

ENGINEERING INFERENCE:

- Monthly schedule cadence is a strong design prior.
- Sparse changes are a strong search prior.
- Historical producer/injector rate distributions can initialize bounds and proposal scales.
- Historical conversion patterns can guide upper-level action candidates.
- Spatial coordinates can define initial region candidates and summaries.

## What History Does Not Tell Us

UNKNOWN / BLOCKED:

- It does not prove physical limits.
- It does not prove optimal future controls.
- It does not prove hydrodynamic connectivity.
- It does not validate a surrogate.
- It does not confirm final Model Z NPV.
- It does not replace organizer validation constraints.

## Parameters Calibratable Now

DATA OBSERVATION based:

- Monthly decision cadence.
- Historical rate priors and proposal scales.
- Trust-region distances from historical control distributions.
- Sparse-change prior.
- Region candidates from coordinates.
- Role-transition prior from observed controls.

## Parameters That Must Wait

BLOCKED or requires surrogate labels:

- Risk penalty weights.
- OOD acceptance thresholds for final decisions.
- Graph-conditioning value.
- Region hydrodynamic usefulness.
- Injection benefit and pressure support strategy.
- True production response to controls.
- Final optimizer budget/quality tradeoff.
- Any confirmed Model Z NPV.

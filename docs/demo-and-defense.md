# AIOS Track 2: demo and defense

> **Superseded for final defense (2026-10-02).** This earlier guide describes the prior R1 product registry/UI snapshot. Its historical run path is not the final CANDIDATE_SAFE identity. Use [docs/defense/README.md](defense/README.md), especially the updated [presentation](defense/01_PRESENTATION_7MIN.md), [demo](defense/05_DEMO_SCRIPT.md), and [audit](defense/10_DOCUMENTATION_FINAL_AUDIT.md). The final physical BHP gate is currently HOLD pending unit-aware revalidation.

This is the judge-facing story for the current repository. It is deliberately
conservative: predicted surrogate screening, local strict OPM evidence and
organizer-native validation are separate evidence levels.

## A. One-sentence product explanation

AIOS Track 2 uses bounded multi-agent planning to direct a constrained numerical
optimizer, a neural WellST surrogate to screen trajectories, Official CHDD to
rank candidates economically, and a separate pinned strict-OPM lane to verify
selected physical incumbents.

The LLM does not calculate NPV, generate physical trajectories, choose final
rates or bypass constraints. The surrogate is a search model, not final
physical truth. OfficialChddAdapter / Official CHDD is the economic authority.
Strict OPM is an explicit verification lane, not the ordinary optimizer loop.

## B. 60-second pitch

AIOS optimizes well controls for a 103-well, 224-month reservoir scenario
starting from the real initial state dated 2007-01-01. Three bounded MAS roles
produce typed search intent; SearchPlanCompiler converts that intent into a
safe search plan; the numerical optimizer creates concrete controls; constraints
reject invalid candidates; the team surrogate predicts trajectories; and the
same Official CHDD implementation scores baseline and candidates.

The product produces an auditable RunResult and wells_schedule.inc, with
provenance, diagnostics and parse-back evidence. The current local physical
evidence is R1-W6-RATE195: +145.98055196608402 M RUB, or +1.2398606654427577%,
in two identical local strict-OPM reproductions. That result is labelled
PROVISIONAL_STRICT_OPM; organizer-native parity and submission NPV are not
confirmed.

## C. Five-minute demo

| Time | Show | Say |
|---|---|---|
| 00:00-00:30 | README and the current evaluator briefing | The problem is bounded reservoir control search with auditable economics, not unconstrained LLM text generation. |
| 00:30-01:15 | Architecture section and UI Overview | MAS proposes search scope; optimizer owns numeric controls; provider owns trajectories; Official CHDD owns economics. |
| 01:15-02:00 | UI Run controls and Scenario inspector | Select baseline-real-initial-state-v1, verify 103 wells, 224 months, initial state 2007-01-01, and team_surrogate artifact identity. |
| 02:00-03:00 | Stored canonical result or a prepared UI run | Show MAS OFF, seed 42, Normal, Recommended Wide-16, budget 256, width 16, baseline 5185.243089, best 5235.051104 and winner well 76. |
| 03:00-04:00 | Current physical evidence page | Show R1-W6-RATE195, well 6 injector RATE 195, the two strict-OPM reproductions, Official CHDD values and zero reproduction difference. Mention H14-001 only as historical evidence. |
| 04:00-04:40 | Evidence badges, diagnostics and claim boundary | Predicted and physical values use different trajectory surfaces. Local strict OPM is not organizer-native validation. |
| 04:40-05:00 | Schedule download and run report | The deliverable is a schedule plus economic result, provenance, diagnostics and reproducibility metadata. |

### Exact UI path

1. Open the experiment console.
2. Start with the approved Smoke scenario and known_stub if the external
   artifact is not installed.
3. For the canonical path, choose team_surrogate only after
   aios-track2 artifacts verify reports the declared artifact as ready.
4. Choose MAS OFF for the clean numerical reference. Use MAS ON only when the
   live Polza configuration is available; it is functional, but objective
   benefit is not confirmed.
5. For the frozen narrow reproduction use budget 2 and width 2.
6. For the recommended expanded screening use budget 256 and width 16.
7. Show search accounting, top candidates, MAS trace, optimizer diagnostics,
   validation status and schedule download.

Do not spend the five-minute slot on random history rows, raw debug JSON or a
live strict-OPM replay. Open H14 evidence as a separate evidence surface.

## D. Architecture explanation

The story is:

1. OptimizationScenario fixes the baseline schedule, historical initial state,
   horizon, constraints, provider, optimizer budget, risk and objective.
2. ScenarioAnalytics exposes facts to the planning roles.
3. Coordinator, Production Planner and Injection Planner return typed,
   bounded intents. They describe scope and priorities, not final rates.
4. SearchPlanCompiler checks identity, horizon, capabilities, regions and
   provenance, then creates SearchPlan.
5. The optimizer generates concrete candidate controls.
6. ConstraintEngine rejects invalid candidates before provider calls where
   possible.
7. TrajectoryProvider returns a project-owned trajectory. The surrogate never
   exposes framework objects to MAS.
8. TrajectoryValidator checks structure, units and provenance.
9. OfficialChddAdapter applies the preserved Official CHDD implementation to
   baseline and candidate trajectories.
10. Candidate ranking selects the best feasible result and the schedule writer
    produces wells_schedule.inc.
11. PhysicalVerificationService may replay an approved current-incumbent
    schedule through pinned strict OPM. This path is explicit and separate;
    H14-001 remains a historical compatibility record.

Authority boundaries:

| Component | Owns | Does not own |
|---|---|---|
| MAS | bounded search intent and orchestration | final rates, physics or economics |
| Optimizer | concrete candidate controls | trajectory truth or CHDD formula |
| ConstraintEngine | admissibility | economic ranking |
| Surrogate | predicted trajectory | final schedule or authoritative NPV |
| OfficialChddAdapter | economic scoring | reservoir physics |
| Strict OPM lane | physical replay evidence | normal search policy or submission labels |

## E. H14-001 explanation

H14-001 is a historical manifest-approved local physical incumbent, not the
current product winner and not a claim that every optimizer run rediscovers the
same candidate.

The golden manifest records:

- candidate: H14-001-consensus-injector-6-rate-200;
- changed well: injector 6;
- intended control: RATE 200;
- observed baseline rates: 160 and 180;
- changed control count: 186 over 224 monthly dates;
- window: 2007-01-01 through 2025-08-01;
- strict OPM: pinned strict-opm-flow 2026.04 image;
- economic authority: OfficialChddAdapter / Official CHDD.

The physical result is:

| Metric | Value |
|---|---:|
| Baseline Official CHDD | 11773.948156824054 M RUB |
| H14-001 Official CHDD | 11918.286708230084 M RUB |
| Delta | +144.3385514060301 M RUB |
| Uplift | +1.2259146166052466% |
| Reproductions | 2 |
| Absolute difference | 0.0 M RUB |
| Verification | PROVISIONAL_STRICT_OPM |
| Organizer-native parity | NOT CONFIRMED |

What is proven: the declared H14 schedule and replay lane produce the same
Official CHDD twice under the pinned local setup. What is not proven: that the
organizer-native Model Z environment gives the same result, that the rate
change is a causal explanation in isolation, or that H14 is the globally best
policy.

## F. Why UI uplift and H14 uplift differ

The figures answer different questions.

- A UI predicted result is Official CHDD applied to a trajectory predicted by a
  provisional surrogate for the selected scenario, artifact, search policy and
  AIOS-managed horizon.
- H14 is Official CHDD applied to a trajectory from a separate local strict-OPM
  replay of a manifest-approved incumbent.
- A narrow run may show about 0.925%, the tested Wide-16 run about 0.9606%,
  and another UI candidate can show a smaller value such as 0.07%. Those are
  candidate- and policy-specific predicted screening values.
- H14 +1.2259% is not the current surrogate uplift. It is a separate physical
  evidence claim with a different trajectory surface and verification label.

The correct answer is not to average or directly compare the percentages.
Surrogate acquisition is useful for searching; physical replay is the stronger
local check for the specific incumbent; organizer-native validation remains
the final external gate.

## G. NPV and CHDD explanation

CHDD is the runtime economic scalar produced by the preserved Official CHDD
implementation. It converts supported trajectory rows into monthly economic
rows, applies configured revenue, operating costs, events, taxes, free cash
flow and discounting, then returns discounted CHDD in M RUB.

The same adapter scores baseline and candidate within a run. Therefore delta is
meaningful only when scenario, horizon, provider, search policy and CHDD version
are held fixed.

The canonical AIOS-managed period is the 224-month control horizon beginning
2007-01-01 and ending at the scenario boundary 2025-09-01. Pre-start evidence
used to construct the initial state is not an AIOS control uplift period.
Historical full-history values, rebased values, predicted surrogate values and
local strict-OPM values must not be presented as one tracker NPV.

Safe wording:

> Official CHDD gives the economic comparison for this run. The displayed
> surrogate number is predicted screening evidence for the AIOS-managed
> horizon, not organizer submission NPV.

Deep reference: economics-and-chdd.md.

## H. Model story

The registry contains distinct roles:

- ec95 / WellST-v1 is the legacy reference and rollback reference used for the
  current provisional canonical screening.
- 6d232 is a conservative checker with baseline_response mode and remains
  hold_not_promoted.
- aggressive_vnext_ensemble is an exploratory ensemble. Disagreement is a
  diagnostic acquisition signal, not calibrated uncertainty, and it remains
  screening-only.
- The committee compares policies such as consensus, aggressive-only,
  diversified and ec95-only. It does not promote a model without independent
  physical labels.

Absolute CHDD values from absolute-prediction, baseline-response and ensemble
families are not directly comparable. The physical incumbent is kept separate
from the surrogate policy champion because physical evidence and surrogate
screening answer different questions.

## I. MAS story

MAS_FUNCTIONAL=true means the Coordinator, Production Planner and Injection
Planner produce valid bounded intents and traces through the current runtime.

MAS_CONFIRMED_BENEFICIAL=false means controlled evidence did not establish an
objective improvement attributable to MAS. This is intentional authority
separation, not a hidden claim: MAS handles planning/orchestration while the
deterministic optimizer, constraints, provider and Official CHDD remain
responsible for numeric correctness.

Why use agents at all? They provide a typed planning boundary that can later
accept richer operational context without allowing an LLM to write rates
directly. The current evidence supports functional orchestration, not a
performance victory claim.

## J. Demo failure plan

If Docker, network or Polza fails:

1. Use the stored Smoke result to prove the offline pipeline.
2. Open the canonical inspector screenshot or stored canonical report.
3. Show the canonical result register and schedule hash.
4. Open current R1 physical evidence and product reproduction JSON; keep H14-001 historical.
5. Show package manifest, artifact manifest and the exact commands in the
   submission-day checklist.
6. Say explicitly which step was unavailable rather than simulating a green
   result.

Fallback artifacts:

- experiments/submission_dry_run/final_status.md;
- experiments/submission_dry_run/final_status.json;
- experiments/final_claim_manifest.json;
- experiments/phase17/golden_physical_incumbent.json;
- experiments/phase17/product_reproduction.json;
- experiments/submission_dry_run/submission_day_checklist.md.

## K. Claims we can safely make

- The project has an auditable end-to-end engineering workflow.
- The canonical scenario contains 103 wells, 224 monthly control points and
  initial state 2007-01-01.
- The current artifact is technically compatible and identity-checked.
- MAS is functional and bounded by SearchPlanCompiler.
- Official CHDD is the shared economic authority for baseline and candidates.
- Canonical predicted screening values are reproducible under their declared
  policy and provisional label.
- R1-W6-RATE195 has two identical local strict-OPM reproductions; H14-001 is historical evidence.
- The package, API/UI path and schedule parse-back are reproducible.

## L. Claims we must not make

- Do not call the provisional surrogate high-fidelity Model Z.
- Do not call H14 organizer-native verified.
- Do not call predicted CHDD submission NPV.
- Do not claim MAS improved the objective.
- Do not claim H14 is globally optimal or causally explained by one control
  without further evidence.
- Do not compare the H14 percentage directly with a surrogate percentage.
- Do not claim strict OPM is the normal optimizer simulator.
- Do not claim artifact weights are included in the release package.

## M. Weakest remaining questions and suggested fixes

1. Organizer-native Model Z parity is still unavailable. Fix: run the
   unchanged official validation lane with protected labels.
2. The tracker NPV period is not verified. Fix: obtain the authoritative
   submission period and label contract.
3. Surrogate accuracy and split labels remain provisional. Fix: receive
   verified dynamic initial-state and blind/test evidence.
4. Artifact redistribution permission is unknown. Fix: obtain written
   permission or provide the artifact through the evaluator channel.
5. MAS objective benefit is not confirmed. Fix: run a controlled, predeclared
   MAS ablation after the physical validation path is available.

## Final flags

DEMO_60S_READY=true
DEMO_5MIN_READY=true
H14_EXPLANATION_READY=true
NPV_EXPLANATION_READY=true
ARCHITECTURE_EXPLANATION_READY=true
MAS_EXPLANATION_READY=true
SURROGATE_STORY_READY=true
JUDGE_QA_READY=true
EVIDENCE_MAP_READY=true
DEMO_FAILURE_FALLBACK_READY=true
OVERCLAIMS_FOUND=5
PUSHED=false
DEFENSE_READY=true

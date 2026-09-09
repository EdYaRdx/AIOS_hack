# Judge Q&A

These answers are intentionally short first and technical second. They describe
the current evidence, not an aspirational future system.

## Product and architecture

### Q1. What does the product actually do?

Short: It searches bounded well-control schedules and ranks them with one
economic authority.

Deep: MAS produces typed search intent, the optimizer creates numeric
controls, the trajectory provider predicts or replays a trajectory, and
Official CHDD scores baseline and candidates.

### Q2. Why use agents at all?

Short: Agents provide a controlled planning boundary for operational intent.

Deep: The boundary can accept richer context while preventing an LLM from
writing rates, invoking CHDD directly or bypassing deterministic components.
Current evidence supports functional orchestration, not objective superiority.

### Q3. Why not use MARL?

Short: MARL was not required on the critical path and would add calibration
and reproducibility risk.

Deep: The accepted architecture keeps the authority chain explicit:
typed intents, SearchPlanCompiler, deterministic optimizer, constraints,
provider and Official CHDD. A future MARL policy would need its own evidence.

### Q4. Why not let the LLM control wells directly?

Short: That would violate the authority boundary.

Deep: The LLM may choose bounded scope and priorities. SearchPlanCompiler and
the optimizer translate that into concrete actions; constraints and economics
remain outside the LLM.

### Q5. What does the Coordinator do?

Short: It combines bounded planning outputs into a typed coordination decision.

Deep: It does not select final rates or calculate economics. Its output is
compiled into SearchPlan and remains auditable in the MAS trace.

### Q6. What do the Production and Injection Planners do?

Short: They propose separate producer and injector search intent.

Deep: Their outputs describe targeted wells, regions, action semantics and
priorities. They do not create Candidate objects or trajectory data.

### Q7. Is MAS beneficial?

Short: MAS_FUNCTIONAL=true; MAS_CONFIRMED_BENEFICIAL=false.

Deep: The MAS path returns valid typed outputs and survives the runtime trace,
but controlled evidence did not prove an objective gain attributable to MAS.
We do not claim otherwise.

### Q8. What prevents an unsafe planner output?

Short: Typed schemas, SearchPlanCompiler and numerical constraints.

Deep: Identity, horizon, provider capability and provenance are checked before
the optimizer receives the plan. Invalid candidates are rejected before
provider calls where possible.

### Q9. What does the optimizer own?

Short: Concrete numerical candidate controls.

Deep: It owns search within the compiled scope and budget. It does not own
reservoir truth or the CHDD formula.

### Q10. How does the system scale to 103 wells?

Short: The canonical scenario and provider contract explicitly cover 103 wells
and 224 monthly points.

Deep: The search is sparse and bounded by budget, discrete width, selected-well
cap, beam and iterations. This is a controlled search space, not an
all-combinations claim.

## Surrogate and physical evidence

### Q11. Is the surrogate high fidelity?

Short: No. The current artifact is provisional_pretrain.

Deep: Artifact identity, schema, hashes, dimensions and trajectory validation
are checked, but organizer-native Model Z parity, blind/test labels and
generalization are not verified.

### Q12. Why do predicted CHDD scales differ from H14?

Short: They come from different trajectory surfaces and evidence lanes.

Deep: Predicted values use the team surrogate over the canonical AIOS-managed
horizon. H14 uses a pinned local strict-OPM replay. Same Official CHDD does
not make the trajectory bases interchangeable.

### Q13. Why is H14 +1.2259% while the UI may show +0.07% or +0.96%?

Short: H14 is physical local evidence; UI values are candidate-specific
surrogate screening values.

Deep: Search policy, candidate, model calibration and trajectory source differ.
The percentages must not be averaged or treated as one leaderboard metric.

### Q14. What exactly is H14-001?

Short: A manifest-approved local physical incumbent for injector 6 at RATE 200.

Deep: The golden manifest records baseline rates 160/180, candidate rate 200,
186 changed controls over the 224-month window and the H14 schedule identity.
It does not prove that rate alone explains all economic change.

### Q15. Why is H14 not found on every run?

Short: H14 is a separately approved incumbent, not a promise about every
bounded search.

Deep: Ordinary search policy, seed, width, budget and provider surface can
produce different candidates. The physical verification endpoint accepts only
the manifest-approved H14 path.

### Q16. How was H14 physically evaluated?

Short: Through the pinned local strict-opm-flow 2026.04 replay lane.

Deep: Two reproductions returned identical Official CHDD, with absolute
difference 0.0. The verification level remains PROVISIONAL_STRICT_OPM and
organizer-native parity is NOT CONFIRMED.

### Q17. Does H14 prove organizer-native performance?

Short: No.

Deep: It proves repeatability of the declared local replay setup. Protected
organizer labels and unchanged native Model Z parity are external blockers.

### Q18. Why keep a physical result that is provisional?

Short: It is useful evidence when its boundary is explicit.

Deep: It demonstrates a reproducible physical-verification lane without
pretending to be official submission validation.

### Q19. Why keep the physical incumbent separate from the model champion?

Short: Physical replay evidence and surrogate acquisition evidence answer
different questions.

Deep: A surrogate can rank a candidate for screening; physical evidence can
accept or reject a specific replay. Promotion requires independent labels.

### Q20. Why only about one percent uplift?

Short: The observed candidate uplift is an evidence result, not a target or
guaranteed ceiling.

Deep: Reservoir economics, constraints, horizon, search policy and candidate
response determine the number. The project does not inflate a modest result
into a universal optimization claim.

## Economics and NPV

### Q21. Who calculates NPV or CHDD?

Short: OfficialChddAdapter / Official CHDD calculates the economic scalar.

Deep: The same preserved organizer implementation scores baseline and
candidate trajectories. The LLM and surrogate do not calculate authoritative
economics.

### Q22. What does CHDD include?

Short: Supported trajectory rows are converted into revenue, cost, tax,
discounted cash-flow and event terms using the Official CHDD implementation.

Deep: The adapter preserves the implementation version and audit decomposition.
It is not a second project-owned formula.

### Q23. What is the AIOS-controlled period?

Short: The canonical control horizon starts 2007-01-01 and spans 224 monthly
points to the scenario boundary 2025-09-01.

Deep: Pre-start history can construct the initial state, but it is not an
AIOS-controlled uplift period and must not be silently submitted as tracker NPV.

### Q24. Can the historical Model Z value be called the project NPV?

Short: No.

Deep: It is a historical organizer/reference surface with different provenance
and time basis. Historical, rebased, surrogate and strict-OPM values must stay
labelled separately.

### Q25. Why compare baseline and candidate?

Short: Delta is meaningful only within the same scenario, provider, horizon,
search policy and CHDD version.

Deep: The baseline is evaluated by the same authority as every candidate, so
the comparison is internally consistent even when the provider is provisional.

### Q26. Is the predicted result submission NPV?

Short: No. It is PREDICTED_SURROGATE screening evidence.

Deep: Submission NPV requires the organizer-native validation environment and
protected labels, which are not available in the current repository.

## Reproducibility and delivery

### Q27. What is the canonical scenario?

Short: baseline-real-initial-state-v1, 103 wells, 224 months, initial state
2007-01-01.

Deep: The approved path is experiments/campaign/configs/baseline_real_initial_state_v1.json,
with the declared initial-state files, schedule and team artifact contract.

### Q28. What is the canonical narrow result?

Short: Seed 42, MAS OFF, budget 2, width 2:
5185.243088568884 to 5233.225587624789 M RUB.

Deep: The selected candidate and schedule hash are recorded in the final
release and submission dry-run evidence, with supported-subset parse-back.

### Q29. What is the recommended Wide-16 result?

Short: Budget 256, width 16, tested max selected wells 2:
5185.243088568884 to 5235.051104321841 M RUB.

Deep: The preset is evidence-backed but not a width-only causal ablation,
because the selected-well cap also changes. The observed winner is well 76.

### Q30. Is the schedule valid?

Short: The generated schedule is parseable in the supported Model Z subset.

Deep: The canonical dry run recorded 224 dates, 23072 controls, zero
overwritten same-date commands and identical CLI/API schedule bytes. This is
not a claim of full Eclipse semantics or organizer-native acceptance.

### Q31. What happens if the artifact is missing?

Short: team_surrogate becomes unavailable and the canonical run fails closed.

Deep: The artifact manifest, required files and checkpoint hash are checked
before provider use. known_stub and synthetic_mock remain offline options.

### Q32. How reproducible is the package?

Short: The fresh package extraction, install, hash audit, Docker build and
HTTP smoke passed.

Deep: The final archive contains 231 allowlisted files, zero manifest hash
mismatches and no .env, virtual environment, tests, weights, caches or BLIND.
Approved organizer reference files remain unchanged.

### Q33. What happens when Polza or Docker is unavailable?

Short: The demo falls back to stored offline evidence and reports the failure.

Deep: The operator should show Smoke, stored canonical reports and H14
evidence, not manufacture a live success. Failure modes are documented with
typed unavailable responses where applicable.

### Q34. Is the API/UI production-ready?

Short: Engineering runtime and API/UI are ready for the documented provisional
workflow; submission readiness is a separate gate.

Deep: UI exposes scenario, provider, MAS, budget, width, diagnostics, traces,
history and schedule download. It must not be read as proof of high-fidelity
or organizer-native validation.

### Q35. Is the API key safe?

Short: POLZA_API_KEY is loaded at the config boundary and is not returned in
HTML, traces, RunResult or error bodies.

Deep: Acceptance checks explicitly search HTML/status surfaces. The release
package contains .env.example, not the local .env.

## Skeptical close

### Q36. What would you do with one more week?

Short: Close external validation gates before tuning the search.

Deep: First obtain organizer-native Model Z parity and tracker label/period,
then verify artifact redistribution and blind/test labels, then run a
predeclared MAS ablation and only after that consider surrogate or optimizer
changes.

### Q37. What is the biggest weakness?

Short: The system is technically auditable but its strongest physical and
surrogate evidence is still provisional against the organizer.

Deep: The honest blocker is not missing UI plumbing; it is external truth:
native parity, protected labels, artifact delivery rights and verified
generalization.

### Q38. What should a judge remember?

Short: The project keeps planning, numerical search, physics and economics
separate and auditable.

Deep: The strongest claim is a reproducible workflow with explicit boundaries,
not an inflated single uplift number. The evidence pack preserves both what
works and what remains unverified.

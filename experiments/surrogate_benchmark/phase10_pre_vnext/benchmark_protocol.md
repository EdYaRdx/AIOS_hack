# Pre-vNext Benchmark Protocol

## Fixed inputs

Use `experiments/campaign/configs/baseline_real_initial_state_v1.json` without
changing its baseline schedule, initial-state file, constraints, CHDD
configuration, provider artifact, or evaluation authority.

The canonical contract is:

- 103 wells;
- real initial state dated `2007-01-01`;
- 224 monthly steps;
- `team_surrogate` artifact `wellst-v1-ec95df7f7c95`;
- current artifact checkpoint SHA256
  `ec95df7f7c9564f1b72623d45f2f15f58a8200428140355e7e1d168dcc05d444`;
- seed set `42`, `43`, `44` for MAS ablation;
- MAS OFF versus MAS ON paired runs;
- `normal` search profile;
- total evaluation budget `2` and `max_discrete_candidates=2` for this
  bounded diagnostic;
- Official CHDD as the common economic authority.

The bounded budget is a diagnostic protocol parameter. It is not an optimizer
tuning decision and must not be presented as a full campaign.

## MAS ablation

For every seed, run MAS OFF and MAS ON with all fixed inputs equal. Record:

- requested and effective SearchPlan families, regions, and wells;
- producer and injector delta candidates;
- generated candidates by family;
- generated, feasible, evaluated, and selected candidate counts;
- baseline, best, delta, and uplift predicted CHDD;
- selected candidate, changed wells, and schedule SHA256;
- runtime, LLM calls, tool calls, fallback, and provider-match status;
- the full runtime report in ignored output for any follow-up audit.

Classify each pair:

- `A`: identical effective schedule;
- `B`: different schedules with the same score;
- `C`: different schedules with different scores.

Do not force MAS to create a difference. Report separately whether MAS is
functional, changes compiled search scope, changes the selected schedule, and
improves the predicted objective.

## Horizon sensitivity

With MAS OFF and the same real initial state, run `12`, `48`, `120`, and `224`
months. Record baseline/best/delta/uplift, selected candidate, hash, changed
wells, and generated family. Treat this as surrogate-only sensitivity.

## NPV provenance

`OfficialChddAdapter` is shared by the benchmark and strict OPM evidence. The
trajectory source differs:

- benchmark values: current surrogate prediction, status
  `predicted_unverified_by_model_z`;
- physical reference: strict OPM replay output, still marked provisional and
  not organizer high-fidelity verified.

The two numeric scales must not be compared as if they were the same trajectory
source. The strict reference is retained only as a separate baseline anchor.

## vNext rerun and promotion contract

When a new artifact arrives, product-side rerun must stop on the first failed
gate:

1. validate artifact manifest, checkpoint hash, schema, dataset/split metadata,
   and required 103-well initial-state compatibility;
2. run direct inference and verify the 224-month output shape and finite values;
3. run exact canonical MAS OFF;
4. run exact canonical MAS ON;
5. run a known hard-negative expected to remain baseline-equivalent;
6. verify candidate ranking, provider provenance, constraints, and schedule
   hashes;
7. compare old artifact `wellst-v1-ec95df7f7c95` versus vNext under identical
   inputs;
8. capture runtime and diagnostics without including secrets or large arrays;
9. make an explicit promotion/rejection decision;
10. only after promotion decision, consider a strict OPM campaign.

No current artifact is changed by this package. No strict OPM campaign is
started by this protocol.

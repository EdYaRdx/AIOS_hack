# Surrogate handoff message

The current autonomous NPV campaign is closed for the provisional artifact
`wellst-v1-ec95df7f7c95`.

The canonical strict-OPM incumbent remains Official CHDD
`11773.948156824054`. We screened HYP-002 through HYP-010 with MAS OFF on the
same 103-well, 224-month setup. Six challengers were replayed by strict OPM;
all completed successfully but were below the incumbent. HYP-007 was the best
surrogate screen (`+47.2774` predicted) and still lost strict OPM (`-144.4428`).
HYP-004/005/008 collapsed to the baseline product schedule and were not
replayed, so they are `UNKNOWN_NOT_REPLAYED`, not false-positive labels.

The main observed failure signal is optimism in injector STOP/rate and
regional-control counterfactuals. This is a small, correlated sample, not a
calibrated error law. HYP-002 also needs baseline identity harmonization
because its replay changes well 6 as well as intended well 76.

Please use `experiments/surrogate_handoff/phase9_campaign_01/` as the next
iteration handoff. Add targeted strict-OPM cases for single-well STOP/rate,
timing, regional subsets and producer controls; keep the blind set protected;
reserve correlated cases for evaluation; and accept a new artifact only under
`next_surrogate_acceptance_contract.json`. Do not continue search tuning or
promote the current artifact automatically.

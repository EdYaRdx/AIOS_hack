# Canonical 224-Month Benchmark: pre-vNext

This directory is the compact, reproducible evidence package for the current
`team_surrogate` artifact before a new surrogate is delivered. It is not a
submission result and it does not contain strict OPM campaign outputs.

## Benchmark subject

| Field | Value |
|---|---|
| Scenario | `baseline-real-initial-state-v1` |
| Wells | 103 |
| Initial state | real state, `2007-01-01` |
| Horizon | 224 monthly steps, through `2025-09-01` (exclusive) |
| Provider | `team_surrogate` |
| Artifact | `wellst-v1-ec95df7f7c95` |
| Artifact fidelity | `provisional_pretrain` |
| Economic authority | `OfficialChddAdapter` / Official CHDD |
| Current product commit | `54035a5c4f504538bc74bf5ddccf818dfa6a6f0f` |

The benchmark applies Official CHDD to trajectories produced by the current
surrogate. Those values are **predicted CHDD**, not strict OPM values. The
separate strict OPM baseline reference is `11773.948156824054`, with confirmed
strict OPM uplift `0.0%`.

## Recorded protocol

`mas_ablation.jsonl` contains paired MAS OFF/ON runs for seeds `42`, `43`, and
`44`. Both modes use the same canonical scenario, provider artifact, initial
state, 224-month horizon, `normal` profile, total evaluation budget `2`, and
`max_discrete_candidates=2`.

`horizon_sensitivity.jsonl` contains MAS OFF runs at `12`, `48`, `120`, and
`224` months, with the same real initial state and seed `42`.

`mas_pairwise_analysis.json` contains the per-seed A/B classification and the
separate MAS claim matrix. The exact future rerun procedure is
[`vnext_rerun_contract.md`](vnext_rerun_contract.md).

The executable protocol is [run_benchmark.py](run_benchmark.py). It uses the
existing runtime and writes full run artifacts only to an ignored output
directory. Re-running it may produce different live MAS planner outputs when
the external LLM route changes; that variation is part of the evidence.

## Scenario catalog audit

The current UI catalog contains three loadable scenarios:

- `phase1-known-stub`: `DEMO/SMOKE`, 1 month, demo initial state;
- `kt2-surrogate-demo`: `DEMO/SMOKE`, 4 months, demo initial state with zero
  dynamic values (no initial observation snapshot);
- `baseline-real-initial-state-v1`: `CANONICAL/EVIDENCE`, 224 months, 103
  wells, real initial state `2007-01-01`.

The four-month demo is unsuitable as physical decision evidence because its
initial state is schedule modes with zero dynamic values. The legacy
`configs/default.json` and `configs/demo.synthetic.json` are not
visible because the current scenario loader rejects their old schema. They are
recorded in `manifest.json` rather than silently treated as benchmark inputs.

## Observed MAS ablation

| Seed | MAS | Predicted delta | Generated | Evaluated | Schedule SHA256 prefix | Runtime ms | Candidates/sec | LLM/tool calls | Fallback |
|---:|:---:|---:|---:|---:|---|---:|---:|---:|:---:|
| 42 | OFF | 47.982499 | 9 | 2 | `cd39238ad434` | 15261.8 | 1.2833 | 0 / 0 | no |
| 42 | ON | 0.319090 | 8 | 2 | `78d943d8b9f3` | 28623.9 | 0.9892 | 6 / 18 | yes |
| 43 | OFF | 47.982499 | 9 | 2 | `cd39238ad434` | 17206.2 | 1.0607 | 0 / 0 | no |
| 43 | ON | 47.982499 | 9 | 2 | `cd39238ad434` | 47440.1 | 1.1187 | 6 / 18 | yes |
| 44 | OFF | 47.982499 | 9 | 2 | `cd39238ad434` | 16272.9 | 1.1192 | 0 / 0 | no |
| 44 | ON | 47.982499 | 9 | 2 | `cd39238ad434` | 46885.6 | 1.1113 | 6 / 18 | yes |

Pair classification is `C` for seed 42 (different schedule and score) and
`A` for seeds 43 and 44 (identical effective schedule and score). The seed 42
MAS ON result is lower, so no beneficial MAS effect is confirmed. MAS is
functional as a typed planner/tool path, but the current evidence does not
support the claim that it improves the numerical objective.

The compiled scope is not stable: the seed 42 MAS ON record contains 84
effective candidate wells, while other records fall back to an empty explicit
well list. Generated numerical families remain dominated by
`rate_plateau_change`; the requested regional families are not executable
without producer/injector regional factors. This is a planner/SearchPlan
follow-up, not a surrogate promotion signal.

## Horizon sensitivity

| Horizon | Baseline predicted CHDD | Best predicted CHDD | Delta | Uplift % | Changed wells |
|---:|---:|---:|---:|---:|---|
| 12 | 1549.762033 | 1559.028017 | 9.265984 | 0.597897 | `6` |
| 48 | 4550.569525 | 4579.935509 | 29.365984 | 0.645325 | `6` |
| 120 | 5228.136609 | 5268.282583 | 40.145974 | 0.767883 | `6` |
| 224 | 5185.243089 | 5233.225588 | 47.982499 | 0.925366 | `6` |

These are surrogate sensitivity observations only. They do not establish
physical or organizer-native performance.

## vNext gate

The current artifact is unchanged and remains the provisional reference. A new
surrogate may be promoted only after the contract in
[benchmark_protocol.md](benchmark_protocol.md) passes, including artifact
hash/schema checks, exact 224-month MAS OFF and ON reruns, a hard-negative,
ranking checks, comparison against `ec95df7f7c95`, and an explicit promotion
decision. Strict OPM campaign work starts only after that gate.

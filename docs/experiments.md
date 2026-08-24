# Experiments

Only executed, reproducible experiments belong in this ledger. Synthetic experiments must be labeled as such and cannot establish Model Z truth.

| ID | Status | Data provenance | Question | Result | Artifacts |
|---|---|---|---|---|---|
| EXP-001 | COMPLETED | SYNTHETIC/MOCK | Can compact/graph ridge ensembles and the full candidate pipeline run deterministically? | Interfaces completed; graph improved constructed synthetic targets but provides no Model Z evidence; 41 candidates evaluated in experiment script | `experiments/configs/exp_001.json`, `experiments/results/EXP-001/result.json` |
| EXP-002 | BLOCKED | VERIFIED MODEL Z required | Does graph conditioning outperform the compact baseline on leakage-safe Model Z trajectories? | No verified labels are available | None |
| EXP-003 | BLOCKED | VERIFIED MODEL Z required | Can unchanged Model Z run authoritatively in a supported high-fidelity simulator? | Blocked by BLK-001 | None |
| CHDD-REG-001 | COMPLETED WITH LIMITATIONS | Organizer official package | Does the supplied Python CHDD core satisfy its packaged methodology tests? | 9 passed; 2 cross-language tests skipped; input-selection module blocked by supplied filename encoding | Console test record in `docs/progress.md` |

## EXP-001 summary

- Deterministic seed: `20260823`; 240 synthetic rows; chronological split 168/36/36.
- Compact synthetic test RMSE: WLPR `3.2939`, WOMR `0.9407`.
- Graph-conditioned synthetic test RMSE: WLPR `0.3343`, WOMR `0.2881`.
- The graph advantage is expected because the synthetic target was constructed with a neighbor signal. It must not be generalized to Model Z.
- Both chronological test segments were flagged OOD relative to the earlier training window, demonstrating fail-visible distribution shift rather than a quality claim.
- The experiment-level optimizer evaluated 41 candidates and produced a synthetic/mock CHDD value. The separate six-month CLI demo evaluated 56 candidates.

No numerical surrogate or optimizer result has been verified against Model Z.

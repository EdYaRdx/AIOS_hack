# Git commit plan

No commit or push is authorized by this pass.

## INCLUDE_IN_FINAL_COMMIT

- `Dockerfile`
- `docs/physical-verification.md`
- current source changes under `src/aios_track2/api`, `mas`, `optimization` and `runtime`
- `tests/test_phase19_operational.py`
- `tests/test_productionization.py`
- `experiments/final_core_hardening/`

## KEEP_LOCAL_EVIDENCE

- `experiments/final_production_ab/`
- `experiments/physical_calibration/`
- `experiments/physical_optimization_campaign/`
- `outputs/final_submission/`
- release staging directories and the externally delivered artifact

## IGNORE

`.env`, `.venv`, generated `outputs/` runtime data, build/dist directories,
Python caches, pytest caches, and local IDE files.

## REMOVE_FROM_RELEASE_ONLY

Research ZIP archives, raw OPM output directories, surrogate model weights,
BLIND/private inputs, and temporary generated staging caches are excluded from
the release archive. They are not deleted from the worktree by this pass.

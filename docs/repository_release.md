# Repository Release Preparation

This document records the hygiene audit for the first GitLab version. It does
not change the architecture and does not authorize a push, tag, or history
rewrite.

## Readiness

- `CORE_INTEGRATION_READY = true`.
- `SPARSE_HIERARCHICAL_OPTIMIZER_READY = true`.
- High-fidelity Model Z and submission readiness remain `false`.
- `PRIVATE_TEAM_GITLAB_READY` is conditional on the team confirming its right
  to store the supplied organizer materials in the private repository.
- `PUBLIC_SAFE_GITLAB_READY = false` while organizer redistribution permission
  and a public asset bootstrap path are unresolved.

## Audit snapshot

At the start of this preparation the working tree was clean on branch `main`,
with the existing GitHub `origin` unchanged. The repository contained 157
tracked files occupying 112,204,217 bytes of Git blob payload. The largest
files were:

| Size | Path | Classification |
|---:|---|---|
| 74.6 MB | `external/organizer/model_z/original/extracted/Model_Z/Model_Z_grid.inc` | organizer original, runtime/reference grid |
| 18.4 MB | `external/organizer/model_z/original/archive/Model_Z_final_OPM.zip` | organizer original archive |
| 7.0 MB | `docs/organizer/3. AIOS_Лекция_Разработка.pdf` | organizer reference |
| 3.4 MB | `docs/organizer/AIOS_Лекция.pptx` | organizer reference |
| 3.1 MB | `external/organizer/model_z/original/extracted/Model_Z/Model_Z_edit.inc` | organizer original |
| 1.8 MB | `docs/organizer/Техническое_задание_хакатона_«AIOS».docx` | organizer reference |
| 1.6 MB | `external/organizer/model_z/original/extracted/Model_Z/Model_Z_sch.inc` | organizer original schedule |

Files over 10 MB are the Model Z grid and archive. The grid is a Git LFS or
private artifact-storage candidate for a future repository design. LFS was not
introduced automatically, and history was not rewritten. The archive and
extracted Model Z tree are intentionally retained for private reproducibility;
they are not safe to publish without permission.

## Asset classification

| Class | Contents | Decision |
|---|---|---|
| A. Project-owned | `src/`, `tests/`, `configs/`, `experiments/`, canonical `docs/` | Keep in the first version |
| B. Organizer runtime material | official CHDD Python modules and the Model Z schedule used by inspection | Keep for private team runs; require a bootstrap/mount path publicly |
| C. Organizer reference | `docs/organizer/`, full Model Z deck and supporting files | Keep only where organizer terms permit it |
| D. Generated/portable organizer-tool artifacts | extracted CHDD `input/`, `output/`, caches, and temporary Excel lock files | Removed from Git tracking; local copies remain and the archive preserves them |
| E. Redundant archive/extraction | CHDD and Model Z archives alongside extracted originals | Retain privately for byte-level provenance; consider artifact storage/LFS later |

The organizer originals themselves were not edited or deleted. The only
organizer files removed from tracking are extracted CHDD input/output artifacts;
their local copies were preserved and remain recoverable from the supplied
archive. CHDD-dependent project test modules now skip with an explicit bootstrap
reason when the official module is absent; the workbook-loader regression also
skips when its optional example workbooks are absent.

## Private and public recommendations

### PRIVATE_TEAM_GITLAB

Reasonably retain the project source, tests, configs, canonical/internal
documentation, immutable organizer references, official CHDD code, and the
Model Z archive/extraction if the team's private use is covered by the
organizer terms. Keep generated `outputs/`, caches, local environments, and
CHDD input/output artifacts out of commits.

### PUBLIC_SAFE_GITLAB

Exclude `docs/organizer/` and all `external/organizer/` originals until written
redistribution permission exists. Publish the project-owned source, tests,
synthetic configs/fixtures, contracts, and claims that can be reproduced
without organizer files. Add a documented private bootstrap or mount step for
the official CHDD and Model Z assets. Until that path and permission exist,
this repository is not public-safe.

## Hygiene results

- `src/aios_track2/` is the only active editable Python source tree.
- `build/`, `dist/`, `*.egg-info/`, `.venv/`, caches, logs, `outputs/`, and
  generated data are ignored.
- Extracted CHDD input/output artifacts are ignored and no longer tracked.
- No `.env`, credential-named file, or obvious API-key/token signature was
  found in the tracked working tree or reasonable recent history scan.
- No absolute Windows user path was found in project configs.
- No license file exists; choosing a license is a human project-owner decision.

## Verification record

The exact commands and final results are recorded in `docs/final_status.md` and
the preparation handoff. The required checks are:

```powershell
python -m pytest -q
python -m compileall -q src tests experiments
python -m pip check
aios-track2 optimize --scenario configs\phase1.known_stub.json
aios-track2 demo
```

No GitLab push, remote change, history rewrite, commit, or release tag is part
of this task.

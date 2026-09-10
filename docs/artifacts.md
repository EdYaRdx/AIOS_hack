# Artifact guide

## Required artifact

Canonical <code>team_surrogate</code> использует repository-owned WellST artifact:

| Поле | Значение |
|---|---|
| Artifact ID | <code>wellst-v1-ec95df7f7c95</code> |
| Role | team surrogate trajectory provider |
| Fidelity | <code>provisional_pretrain</code> |
| Install path | <code>artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42</code> |
| Size | 1,117,761 bytes |
| Checkpoint SHA-256 | <code>ec95df7f7c9564f1b72623d45f2f15f58a8200428140355e7e1d168dcc05d444</code> |
| Manifest SHA-256 | <code>d60a3e7223fed58bfa980af0372a5e93bfc18763b71ce84068cff5012e6c8951</code> |
| Redistribution | not assessed; verify terms before publishing outside the repository |

Machine-readable delivery contract:
[<code>experiments/phase17/artifact_manifest.json</code>](../experiments/phase17/artifact_manifest.json).

## Checkout contract

The canonical inference files are tracked at the exact path:

~~~text
<repo-root>/artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/
~~~

The directory contains exactly the minimal immutable inference set:

~~~text
manifest.json
metrics.json
model_config.json
model_state_dict.pt
normalization.json
runtime_context.json
runtime_context.npz
~~~

Install the optional runtime and verify from the repository root:

~~~powershell
.\\.venv\\Scripts\\python.exe -m pip install -e ".[surrogate]"
.\\.venv\\Scripts\\aios-track2.exe artifacts status
.\\.venv\\Scripts\\aios-track2.exe artifacts verify
~~~

<code>artifacts verify</code> checks required files, schema, artifact identity and
hashes. It does not silently select another checkpoint.

## Status meanings

- <code>ready</code> — required identity and checkpoint hash match.
- <code>missing</code> — required directory/file is absent.
- <code>hash_mismatch</code> — delivered bytes do not match the manifest.
- <code>artifact_schema_invalid</code> — contract or metadata is incompatible.
- optional PyTorch missing — artifact may exist, but provider is unavailable.

Missing or wrong artifact is fail-closed. There is no automatic fallback from
<code>team_surrogate</code> to <code>known_stub</code> or
<code>synthetic_mock</code>.

## Providers without weights

<code>known_stub</code> uses predefined trajectory cases and
<code>synthetic_mock</code> uses deterministic development trajectories. Both
work without external weights and are not Model Z physics.

<code>model_z</code> is deliberately unavailable until a verified high-fidelity
truth path exists.

## Docker

The Docker image copies the same canonical artifact bytes at the same path. No
host artifact mount or manual project-specific download is required:

~~~powershell
docker run --rm -p 8000:8000 -v "$($PWD.Path)\\outputs:/app/outputs" --name aios-track2 aios-track2:release
~~~

The provider catalog and <code>/api/status</code> expose the same delivery
contract state. A missing required file or checkpoint hash mismatch makes
<code>team_surrogate</code> unavailable before the optimizer starts; there is no
fallback to another checkpoint. Use <code>artifacts status</code> for a concise
diagnosis and <code>artifacts verify</code> as the fail-closed acceptance check.

The Docker build context allowlists only this canonical artifact; other local
artifacts remain ignored and outside the image. The artifact is provisional
model evidence, and redistribution terms should be confirmed before publishing
it outside the repository.

The default runtime path is repository-relative. An advanced deployment may set
<code>AIOS_TEAM_SURROGATE_ARTIFACT</code> to an explicit alternate artifact, but
the standard checkout does not require that override.

## Provenance

A valid trajectory report preserves artifact ID, model/provider version,
dataset version, device, fidelity and relevant schema/hash metadata. Framework
objects do not cross the <code>TrajectoryProvider</code> boundary.

# Artifact guide

## Required artifact

Canonical <code>team_surrogate</code> требует внешний WellST artifact:

| Поле | Значение |
|---|---|
| Artifact ID | <code>wellst-v1-ec95df7f7c95</code> |
| Role | team surrogate trajectory provider |
| Fidelity | <code>provisional_pretrain</code> |
| Install path | <code>artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42</code> |
| Size | 1,117,761 bytes |
| Checkpoint SHA-256 | <code>ec95df7f7c9564f1b72623d45f2f15f58a8200428140355e7e1d168dcc05d444</code> |
| Manifest SHA-256 | <code>d60a3e7223fed58bfa980af0372a5e93bfc18763b71ce84068cff5012e6c8951</code> |
| Redistribution | unknown; obtain owner permission |

Machine-readable delivery contract:
[<code>experiments/phase17/artifact_manifest.json</code>](../experiments/phase17/artifact_manifest.json).

## Installation

Weights intentionally do not live in Git or the normal source package. Extract
the supplied artifact so that the path is exactly:

~~~text
<repo-root>/artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/
~~~

The directory must contain at least:

~~~text
manifest.json
metrics.json
model_config.json
model_state_dict.pt
normalization.json
runtime_context.json
runtime_context.npz
~~~

Install the optional runtime and verify:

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

For a containerized surrogate run, mount the host artifact read-only:

~~~powershell
docker run --rm -p 8000:8000 -v "$($PWD.Path)\\outputs:/app/outputs" -v "$($PWD.Path)\\artifacts:/app/artifacts:ro" --name aios-track2 aios-track2:release
~~~

The provider catalog and <code>/api/status</code> expose the same delivery
contract state. A missing required file or checkpoint hash mismatch makes
<code>team_surrogate</code> unavailable before the optimizer starts; there is no
fallback to another checkpoint. Use <code>artifacts status</code> for a concise
diagnosis and <code>artifacts verify</code> as the fail-closed acceptance check.

The Docker image contains the provider contract and code, not the ignored
checkpoint weights. Keep the artifact outside the image unless redistribution
has been approved.

## Provenance

A valid trajectory report preserves artifact ID, model/provider version,
dataset version, device, fidelity and relevant schema/hash metadata. Framework
objects do not cross the <code>TrajectoryProvider</code> boundary.

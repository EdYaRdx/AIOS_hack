# Reproducibility

## Provenance contract

A reproducible run must identify:

- source HEAD and whether the tree was dirty;
- code diff hash when the tree was dirty;
- scenario ID, config hash and resolved relative inputs;
- initial-state identity and hash;
- provider/artifact ID, checkpoint hash and fidelity;
- seed, evaluation budget, search width/profile and effective SearchPlan;
- generated schedule hash;
- report/manifest hashes;
- trajectory and replay hashes when present;
- Official CHDD implementation version;
- strict OPM image digest and simulator version for physical runs.

The run report/manifest are the machine-readable authority for one run. Do not
copy a mutable run ID into product documentation as a stable claim.

## Quick deterministic reproduction

No external artifact is needed:

~~~powershell
.\\.venv\\Scripts\\aios-track2.exe optimize --scenario configs/phase1.known_stub.json --optimization-budget 2 --search-width 2
~~~

This checks the offline provider, constraints, Official CHDD, writer and
supported-subset parser path.

## Canonical predicted reproduction

The canonical artifact is included in the checkout. Verify the declared bytes,
then run:

~~~powershell
.\\.venv\\Scripts\\aios-track2.exe artifacts verify
.\\.venv\\Scripts\\aios-track2.exe optimize --scenario experiments/campaign/configs/baseline_real_initial_state_v1.json --optimization-budget 2 --search-width 2
~~~

Frozen values:

~~~text
scenario = baseline-real-initial-state-v1
provider = team_surrogate
artifact = wellst-v1-ec95df7f7c95
seed = 42
budget = 2
search width = 2
baseline Predicted CHDD = 5185.243088568884
best Predicted CHDD = 5233.225587624789
delta = 47.982499055905464
validation = development_only
~~~

The run's parsed schedule is supported-subset parse-back evidence, not strict
OPM physical verification.

The recommended expanded preset is reproduced with budget `256`,
`search_preset=recommended_wide_16`, discrete width `16` and
`max_selected_wells=2`:

~~~text
baseline Predicted CHDD = 5185.243088568884
best Predicted CHDD = 5235.051104321841
delta = 49.808015752957544
selected well = 76
validation = development_only
~~~

This preset widens two search dimensions together. It is evidence for a useful
bounded policy, not proof that width alone caused the difference.

## Current physical reproduction

Check capability first:

~~~powershell
.\\.venv\\Scripts\\aios-track2.exe opm-capability
.\\.venv\\Scripts\\aios-track2.exe verify-golden-physical
~~~

The current approved lane uses the manifest-approved R1 schedule and does not
accept a browser-supplied arbitrary schedule path. The legacy
`verify-golden-physical` command remains an explicit H14 compatibility command.
Expected current evidence:

~~~text
baseline = 11773.948156824054 M RUB
candidate = 11919.928708790138 M RUB
delta = 145.98055196608402 M RUB
uplift = 1.2398606654427577%
reproductions = 2
absolute difference = 0.0
level = PROVISIONAL_STRICT_OPM
organizer-native = NOT CONFIRMED
~~~

This is expensive compared with offline optimization. It is not part of the
ordinary test suite.

## Release package provenance

The packaging command creates a deterministic allowlisted ZIP with
<code>package_manifest.json</code> and <code>checksums.sha256</code>:

~~~powershell
.\\.venv\\Scripts\\aios-track2.exe package --output outputs/submission.zip
~~~

A separately generated package can include the same weights explicitly:

~~~powershell
.\\.venv\\Scripts\\aios-track2.exe package --output outputs/submission_with_artifact.zip --include-artifact artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42
~~~

The package command keeps its historical opt-in behavior for binary weights;
this does not affect the self-contained repository or Docker image. It excludes
<code>.env</code>, caches and generated outputs by default.
<code>canonical_package_sha256</code> is the normalized deterministic digest used
by release receipts.

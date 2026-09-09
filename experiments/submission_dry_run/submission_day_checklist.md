# Submission-day checklist

This checklist is intentionally literal. Run it from a fresh clone or fresh
archive extraction and keep the external surrogate artifact outside the source
archive unless redistribution is explicitly approved.

## Clean setup

    py -3.11 -m venv .venv
    .\\.venv\\Scripts\\python.exe -m pip install -e ".[dev,surrogate]"
    .\\.venv\\Scripts\\aios-track2.exe status

Expected: the application is installed, the source tree is src/aios_track2,
and no secret is required for offline mode.

## Minimal offline demo

    .\\.venv\\Scripts\\aios-track2.exe artifacts verify
    .\\.venv\\Scripts\\aios-track2.exe optimize --scenario configs/phase1.known_stub.json --optimization-budget 2 --search-width 2

Expected: known-stub run succeeds; it is a development lane and not Model Z
verification.

## External artifact onboarding

Place the separately delivered artifact under the documented
artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/
directory, then run:

    .\\.venv\\Scripts\\aios-track2.exe artifacts status
    .\\.venv\\Scripts\\aios-track2.exe artifacts verify

Proceed only when the artifact ID, required files and checkpoint hash match the
delivery manifest.

## Canonical evaluator run

    .\\.venv\\Scripts\\aios-track2.exe optimize --scenario experiments/campaign/configs/baseline_real_initial_state_v1.json --optimization-budget 2 --search-width 2

Record the run report, schedule path, schedule SHA-256, provider/artifact
identity, validation status and parse-back result. The expected provisional
screening is 5185.243088568884 -> 5233.225587624789 M RUB; this is not a
tracker NPV claim.

## Docker/UI

    docker build -t aios-track2:release .
    docker run --rm --name aios-track2 -p 8000:8000 -v "$($PWD.Path)\\outputs:/app/outputs" -v "$($PWD.Path)\\artifacts:/app/artifacts:ro" aios-track2:release

Open http://127.0.0.1:8000/. Verify the scenario catalog, canonical
inspector, artifact state, MAS controls, run result, schedule download and
run history. Do not treat a green UI result as strict OPM or organizer-native
parity.

## Stop conditions

Stop and record the failure if:

- artifact verification is missing or hash-mismatched;
- the canonical provider is unavailable;
- the result is not NOT_VALIDATION_READY for provisional surrogate screening;
- a schedule cannot be parsed back in the supported subset;
- the package contains secrets, .env, weights or uncontrolled files;
- the claimed tracker period or NPV cannot be established from authoritative
  evidence.

## Final release gate

    .\\.venv\\Scripts\\python.exe -m pytest -q
    .\\.venv\\Scripts\\python.exe -m compileall -q src tests experiments
    .\\.venv\\Scripts\\python.exe -m pip check
    git diff --check
    .\\.venv\\Scripts\\aios-track2.exe package --output outputs/release-candidate/submission.zip

Before submission, seal the source in a commit, rebuild the package, recompute
the external SHA-256, and repeat the relevant clean-environment checks.

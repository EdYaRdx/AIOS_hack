# AIOS Hackathon - Track 2

This repository contains a project-owned prototype for risk-aware well-control
schedule optimization. It uses typed field state and schedules, deterministic
constraint handling, trajectory providers, the organizer's official CHDD
calculation, and a sparse hierarchical optimizer.

## Current status

- `CORE_INTEGRATION_READY = true`: the deterministic offline integration path is
  implemented and tested.
- `SPARSE_HIERARCHICAL_OPTIMIZER_READY = true`: the evidence-based sparse search
  is implemented and tested on offline providers.
- High-fidelity Model Z and submission readiness remain `false`.

The repository does not claim a trained Model Z surrogate, a simulator-verified
schedule, or a confirmed Model Z NPV. Synthetic and known-stub results are
interface and integration evidence only.

## Architecture

```text
OptimizationScenario
        |
        v
OfflineFieldCoordinator -> structured MAS traces
        |
        v
ConstraintEngine -> hard reject or visible repair
        |
        v
Sparse hierarchical Optimizer
        |
        v
TrajectoryProvider
  known_stub / synthetic_mock / surrogate / model_z
        |
        v
CandidateEvaluator -> official CHDD -> risk-adjusted score
        |
        v
best candidate -> Model Z schedule writer -> parse-back validation
```

The official CHDD implementation remains the economic authority. The provider
boundary returns trajectories and provenance; it does not expose ML-framework
objects. Model Z execution fails closed while an unchanged authoritative
simulator path is unavailable.

## Implemented

- Typed domain contracts for field state, controls, trajectories, candidates,
  constraints, risk diagnostics, and MAS messages.
- Read-only Model Z schedule parser and conservative supported-subset writer.
- Configuration-driven constraint checks, visible repairs, and hard rejection.
- Frozen `TrajectoryProvider` contract with typed failures and provenance.
- Deterministic `KnownStubTrajectoryProvider` and explicit synthetic mock.
- JSON `OptimizationScenario` loading and provider factory.
- Sparse hierarchical search with plateau events, regional allocation, selected
  well refinement, stable caching, seeded budgets, and diagnostics.
- Offline coordinator with structured agent traces; no external credentials are
  needed for the offline path.
- Official CHDD adapter, provisional schedule export, CLI, and local status UI.

## Not implemented

- Polza.ai or live LLM integration.
- A trained or validated Model Z surrogate.
- An unchanged-Model-Z high-fidelity simulator run.
- Complete machine-readable organizer validation limits.
- A simulator-verified final schedule or submission NPV.

## Repository structure

```text
src/aios_track2/       editable project source; the only active Python source tree
tests/                 project tests
configs/               demo and scenario configuration
experiments/           reproducible synthetic experiment
docs/                  canonical architecture, contracts, blockers, and status
docs/internal/         internal research, review, and organizer prompt notes
docs/decisions/        accepted architecture decision records
external/organizer/    immutable organizer references for private team use
```

Generated files belong under ignored `outputs/`. Do not edit or use a generated
`build/` tree as source.

## Setup

Python 3.11 or 3.12 is required.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

Run the project checks:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m compileall -q src tests experiments
.\.venv\Scripts\python.exe -m pip check
```

The latest verified run contains 46 passing project tests. Re-run the commands
above after changing the repository; this number is a release-status snapshot,
not a promise that future tests will be unchanged.

## Commands

Known-stub offline integration scenario:

```powershell
.\.venv\Scripts\aios-track2.exe optimize --scenario configs\phase1.known_stub.json
```

Deterministic synthetic demo:

```powershell
.\.venv\Scripts\aios-track2.exe demo
```

Other local commands:

```powershell
.\.venv\Scripts\aios-track2.exe status
.\.venv\Scripts\aios-track2.exe inspect-model-z
.\.venv\Scripts\aios-track2.exe serve --host 127.0.0.1 --port 8000
.\.venv\Scripts\python.exe experiments\exp_001_synthetic_smoke.py
```

The demo and scenario command write deterministic, ignored artifacts below
`outputs/`. They are provisional and are not final organizer submissions.

## Organizer assets and publication

The `docs/organizer/` and `external/organizer/` trees contain materials supplied
for the hackathon. The private team version may retain the immutable originals
when the team's use is covered by the organizer terms. They are needed locally
for the official CHDD adapter and Model Z schedule inspection.

Do not publish those files to a public repository unless redistribution is
explicitly permitted. A public-safe distribution should ship project code,
tests, configs, and synthetic fixtures, then bootstrap or mount organizer assets
privately. See `docs/repository_release.md` for the asset classification and
release recommendation. No license is invented by this repository; the license
decision remains with the project owners.

## Reproducibility and limitations

Offline known-stub and synthetic runs are deterministic for a fixed Python
environment, configuration, and seed. The official CHDD adapter is authoritative
for the economic calculation applied to the supplied trajectory, but that does
not make the trajectory high-fidelity. Synthetic/surrogate result != Model Z
verified result.

See `docs/final_status.md`, `docs/blockers.md`, and
`docs/trajectory_provider_contract.md` for the detailed status and contracts.

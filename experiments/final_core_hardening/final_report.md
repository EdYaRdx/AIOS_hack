# Final core hardening report

Audit date: `2026-09-10`
Scope: release hardening and clean acceptance. Algorithmic architecture is frozen; no strict OPM replay was started in this pass.

## Authoritative state

The current physical incumbent is `R1-W6-RATE195`: well 6 injector `RATE195`, effective `2007-01-01`, 224 months. Official CHDD is `11919.928708790138 M RUB`, baseline is `11773.948156824054 M RUB`, delta is `+145.98055196608402 M RUB`, uplift `+1.2398606654427577%`. The result is `PROVISIONAL_STRICT_OPM`, reproduced twice with absolute difference `0.0`; organizer-native parity is not confirmed.

`H14-001-consensus-injector-6-rate-200` remains historical evidence only. The final handoff schedule is the byte-identical R1 copy at `outputs/final_submission/wells_schedule.inc`, SHA-256 `001334e2bf32e9583e2a65605fd4e7cf25990574a09f15c9b31fdedf8ec5257b`, 1,063,391 bytes. Parse-back passed with 103 semantic wells and 224 schedule steps.

## Predicted lane

Canonical `team_surrogate` uses artifact `wellst-v1-ec95df7f7c95` under its external delivery contract. Frozen predicted evidence is baseline `5185.243088568884`, width 2 best `5233.225588`, width 16 best `5235.051104`, and width 32 best `5235.051104`. The matched typed-policy A/B is functional and traceable, but MAS has no demonstrated numerical or physical value, so the policy remains `OPTIONAL_MAS`.

## Clean acceptance

- Fresh venv install: pass; `pip check` pass; `compileall` pass; missing artifact is reported as typed `missing` until externally mounted.
- Fresh Docker build: `aios-track2:release-candidate-20260910` pass.
- Docker UI/API: `/` 200; catalog has 3 scenarios; canonical inspector is 103 wells, 224-month optimization and evaluation horizons.
- With the declared artifact mounted read-only, canonical MAS OFF and MAS ON both ran through the API at budget 2, width 2. MAS OFF returned `5185.243088568884 -> 5233.225587624793`; MAS ON returned the same result with trace count 9. This is an operational smoke result, not a MAS-value claim.
- Schedule download returned HTTP 200 and `wells_schedule.inc`.
- Physical capability reports current R1 and a blocked execution environment when pinned OPM is unavailable; this is not reported as candidate failure.
- Full repository suite previously passed: `235 passed`; compileall, pip check and diff check passed. No strict OPM replay was executed in this pass.

## Release boundaries

The packet and clean staging contain no `.env`, credentials, surrogate weights, BLIND/private inputs, virtual environments, caches, raw OPM outputs or developer-only paths. Surrogate weights remain an external read-only artifact delivery. The release ZIP is `outputs/aios-track2-release-candidate-20260910.zip`, 36,444,108 bytes, SHA-256 `896300bd54a2b8ded7ed859398a8a697cf04048fff03260a39b6aae601a73e65`.

## Flags

```text
ALGORITHM_ARCHITECTURE_FROZEN=true
CORE_RUNTIME_READY=true
API_READY=true
CURRENT_PHYSICAL_INCUMBENT_VERIFIED=true
FINAL_SCHEDULE_VERIFIED=true
FINAL_SCHEDULE_PARSEBACK_PASS=true
FINAL_TRACKER_PACKET_READY=true
PORTABILITY_READY=true
SECURITY_READY=true
CLEAN_ACCEPTANCE_PASS=true
DOCKER_PASS=true
TESTS_PASS=true
FINAL_RELEASE_ZIP_CREATED=true
HIGH_CRITICAL_DEFECTS=0
PUSHED=false
COMMITTED=false
```

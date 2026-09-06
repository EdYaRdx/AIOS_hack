# Phase 15 UI review

Date: 2026-09-06

## Scope

Phase 15 was implemented as a product-experience pass over the existing
FastAPI experiment console. Numerical code, provider contracts, optimizer
semantics, Official CHDD and the public API request model were not redesigned.

The UI now provides:

- an overview with independent Engineering, Model runtime, Search, Physical
  evidence and Submission gates;
- a pre-run summary with scenario, horizon, wells, provider, MAS, budget and
  search width;
- explicit predicted-versus-physical evidence boundaries;
- result metrics, selected candidate, changed-well summary, economics basis,
  top candidates, MAS trace and optimizer diagnostics;
- responsive table containers and accessible labels/status regions;
- concise client error messages while technical details remain server-side;
- duplicate-submit protection without synthetic progress reporting.

The UI continues to use the approved scenario catalog and the existing
`search_width -> max_discrete_candidates` request field. `OfficialChddAdapter`
remains the economic authority.

## Figma review

The supplied Figma file `FBGMylThyeCsnYHfQdPzQ0`, page `0:1`, was inspected.
It contained an empty canvas with no selectable layer or design component.
There was therefore no concrete Figma layout or token set to reproduce. The
implementation follows the requested industrial workspace direction, but
`FIGMA_ALIGNED=false` remains the honest status until a populated reference is
provided.

## Evidence boundary

The product surface labels team-surrogate output as predicted/provisional and
shows the strict-OPM physical baseline separately. A predicted candidate is
not presented as a physical replay, organizer-parity result or submission NPV.
The physical candidate replay status comes from the existing run report.

## Phase 15 flags

```text
FIGMA_INSPECTED=true
FIGMA_ALIGNED=false
UI_INFORMATION_ARCHITECTURE_READY=true
PREDICTED_PHYSICAL_UI_SEPARATION_CLEAR=true
NPV_UI_READY=true
RUN_FLOW_READY=true
ERROR_UX_READY=true
ACCESSIBILITY_AUDITED=true
RESPONSIVE_AUDITED=true
DOCKER_UI_PASS=true
TESTS_PASS=true
ORGANIZER_ORIGINALS_CHANGED=false
BLIND_TOUCHED=false
PUSHED=false
READY_FOR_FINAL_PREPRODUCTION_PASS=true
```

`DOCKER_UI_PASS=true` records a source-backed FastAPI UI/API smoke in a pinned
Docker image with the changed `src` mounted read-only. The already-running
user container was not silently treated as a fresh build of the changed
source; rebuilding the heavy production image remains a release-environment
check.

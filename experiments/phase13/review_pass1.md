# Phase 13 review pass 1

## Findings

1. The Phase 12 frozen evidence is reproducible from tracked compact files.
2. The existing Top-K physical lane is prepared but cannot run because OPM is
   unavailable.
3. The generator scope is concentrated by `max_selected_wells=2`; width alone
   does not broaden it.
4. The API had two additive hardening gaps: absolute artifact paths in public
   provider metadata and unguarded model-config parsing.

## Corrective decisions

- Add a generation-only fixed-budget scope experiment.
- Record `code_head` in runtime reports and manifests.
- Sanitize public provider paths and degrade malformed metadata to `unknown`.
- Keep optimizer defaults, Official CHDD, constraints, MAS authority, and
  organizer originals unchanged.

No strict OPM run was attempted.

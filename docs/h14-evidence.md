# H14-001 — golden physical evidence

## Идентичность

| Поле | Значение |
|---|---|
| Candidate | <code>H14-001-consensus-injector-6-rate-200</code> |
| Scenario | <code>baseline-real-initial-state-v1</code> |
| Initial state | 2007-01-01, 103 wells |
| Product schedule | <code>experiments/phase17/golden/H14-001-consensus-injector-6-rate-200.inc</code> |
| Verification backend | strict OPM Flow <code>2026.04</code> |
| OPM image | digest-pinned <code>openporousmedia/opmreleases@sha256:18c497f6a918c160cd290081d4163abf6e2c349797e18e3b5669c9095044adff</code> |
| Economic authority | <code>OfficialChddAdapter/Official CHDD</code> |

## Control semantics

Candidate меняет только injector well <code>6</code>, control mode <code>RATE</code>, candidate rate
<code>200</code>. В baseline audit наблюдались rates <code>160</code> и <code>180</code>. Effective parsed
window: <code>2007-01-01</code> — <code>2025-08-01</code>, 224 dates, 186 changed controls.

The parser audit also reports 10 same-date overwritten command events in the
source history. Это диагностическое свойство исходного command stream; оно не
означает, что organizer original был изменён.

## Result

| Показатель | Значение |
|---|---:|
| Baseline Official CHDD | <code>11773.948156824054 M RUB</code> |
| H14-001 Official CHDD | <code>11918.286708230084 M RUB</code> |
| Delta | <code>+144.3385514060301 M RUB</code> |
| Uplift | <code>+1.2259146166052466%</code> |
| Reproduction count | <code>2</code> |
| Reproduction absolute difference | <code>0.0</code> |
| Verification level | <code>PROVISIONAL_STRICT_OPM</code> |
| Organizer-native confirmation | <code>NOT CONFIRMED</code> |

<code>CHDD</code> — M RUB; values are produced by Official CHDD after the strict OPM
trajectory export. The decomposition is descriptive evidence, not causal
attribution to one physical or economic component.

## Two reproductions

The first and second physical verification records are preserved in the phase17
evidence chain. Both reproduce the same H14 Official CHDD and report absolute
difference <code>0.0</code>. The product reproduction manifest additionally records
schedule/replay hashes, trajectory comparison and economic decomposition.

Machine-readable sources:

- [golden_physical_incumbent.json](../experiments/phase17/golden_physical_incumbent.json)
- [product_reproduction.json](../experiments/phase17/product_reproduction.json)
- [phase17 golden schedule](../experiments/phase17/golden/H14-001-consensus-injector-6-rate-200.inc)
- [authoritative final claim manifest](../experiments/final_claim_manifest.json)

## Limitation

This evidence proves a local, bounded, pinned strict-OPM replay for the approved
incumbent. It does not prove:

- unchanged organizer Model Z parity;
- organizer-native verified uplift;
- submission NPV;
- general surrogate accuracy;
- that MAS caused the H14 improvement.

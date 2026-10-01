# Physical verification

> **Registry scope notice (2026-10-02).** The sections below document the prior application registry, which names R1-W6-RATE195. The defense brief identifies CANDIDATE_SAFE as a separate final candidate; its local packet is not in Git and the reviewed UI registry was not updated. Do not transfer R1 evidence to CANDIDATE_SAFE. The final local BHP audit is HOLD pending a consistent bara/atm comparison; see [the defense audit](defense/10_DOCUMENTATION_FINAL_AUDIT.md).

## Current campaign state

The active provisional incumbent is `R1-W6-RATE195`, not a hardcoded H14
winner. Its recorded Strict OPM result is `11919.928708790138` M RUB with
delta `+145.98055196608402` M RUB and an independent replay absolute
difference of `0.0`. The historical H14 result remains stored evidence, while
organizer-native high-fidelity parity remains unconfirmed.

**Current registry note.** The product runtime resolves the approved current
incumbent `R1-W6-RATE195`; `H14-001` remains historical evidence and is used by
the legacy H14 verification command only. The H14-only wording in that command
description does not change the current incumbent or the API capability route.

Surrogate and committee rankings are acquisition evidence only. A challenger,
EC95 model, or multiwell candidate cannot replace the Official CHDD/Strict OPM
verification lane without a separate promotion decision.

## Что проверяет strict OPM

Strict OPM — отдельный, явно запрашиваемый physical verification lane. Для
текущего продукта он принимает только identity из approved incumbent registry.
Текущий product incumbent — <code>R1-W6-RATE195</code>; historical
<code>H14-001</code> сохраняется для compatibility и не показывается как текущий
winner. Lane делает:

~~~text
approved wells_schedule.inc
  -> fresh compatibility work directory
  -> pinned OPM Flow
  -> upstream trajectory export
  -> OfficialChddAdapter
  -> PhysicalVerificationResult
~~~

Normal optimizer не вызывает эту lane. Результат не перезаписывает predicted
RunResult и не превращает surrogate в high-fidelity model.

## Уровни утверждений

| Level | Можно утверждать |
|---|---|
| <code>PREDICTED_SURROGATE</code> | Official CHDD посчитан на trajectory, которую выдал provider |
| <code>PROVISIONAL_STRICT_OPM</code> | конкретный schedule прошёл локальный pinned OPM replay и Official CHDD |
| <code>ORGANIZER_NATIVE_VERIFIED</code> | organizer-native unchanged Model Z parity подтверждён |

Текущий R1 имеет второй уровень. Третий уровень не подтверждён. Успешный
локальный replay не доказывает organizer parity, submission NPV или общую
accuracy surrogate.

## Capability requirements

Проверка:

~~~powershell
.\\.venv\\Scripts\\aios-track2.exe opm-capability
~~~

Нужны:

- работающий Docker daemon или verified native Flow path;
- digest-pinned image
  <code>openporousmedia/opmreleases@sha256:18c497f6a918c160cd290081d4163abf6e2c349797e18e3b5669c9095044adff</code>;
- Flow version <code>2026.04</code>;
- immutable Model Z inputs under
  <code>external/organizer/model_z/original/extracted/Model_Z</code>;
- pinned upstream replay sources;
- writable isolated output directory.

В текущем проверенном окружении native Flow отсутствует, Docker path
доступен, required inputs доступны, strict OPM executable = true.

## Verification commands

H14 command не принимает arbitrary schedule path:

~~~powershell
.\\.venv\\Scripts\\aios-track2.exe verify-golden-physical
~~~

CLI возвращает <code>0</code> только для <code>SUCCEEDED</code>; blocked/failed verification
возвращает non-zero и typed <code>failure_code</code>. API использует
<code>POST /api/physical-verifications</code>, UI показывает capability и результат
отдельно.

## Direct replay lane

Для явно разрешённого product schedule используется:

~~~powershell
.\\.venv\\Scripts\\aios-track2.exe replay-opm --schedule &lt;path&gt; --output &lt;record.json&gt; --months 224
~~~

По умолчанию выбран pinned upstream pipeline. Эта команда нужна для отдельной
campaign/replay работы; она не является обычным optimizer path. Working copy
может получить compatibility transform, но organizer original остаётся
read-only и не изменяется.

## Historical H14-001 result

- candidate: <code>H14-001-consensus-injector-6-rate-200</code>;
- scenario: <code>baseline-real-initial-state-v1</code>;
- baseline: <code>11773.948156824054 M RUB</code>;
- incumbent: <code>11918.286708230084 M RUB</code>;
- delta: <code>+144.3385514060301 M RUB</code>;
- uplift: <code>+1.2259146166052466%</code>;
- two reproductions, absolute difference <code>0.0</code>;
- economic authority: <code>OfficialChddAdapter/Official CHDD</code>;
- status: <code>PROVISIONAL_STRICT_OPM</code>;
- organizer-native uplift: <code>NOT CONFIRMED</code>.

This is retained historical evidence, not the active campaign incumbent.
Manifests and the control audit are in [h14-evidence.md](h14-evidence.md).

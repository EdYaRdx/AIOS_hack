# Blockers

| ID | Priority | Type | Status | Description | Impact / containment |
|---|---|---|---|---|---|
| BLK-001 | P0 submission | External | OPEN | No verified authoritative simulator path for unchanged Model Z; OPM Flow compatibility remains unverified around `PINCHREG`. | Real high-fidelity labels, simulator-confirmed schedule, and confirmed Model Z NPV remain blocked. Preserve a simulator interface and explicit mocks only. |
| BLK-002 | P1 | External | OPEN | Complete organizer validation constraint values are not available as a machine-readable contract. | Implement configuration slots and distinguish unknown constraints from satisfied constraints; never invent limits. |
| BLK-003 | P2 | Repository | CONTAINED | `docs/internal/prompts/prompt_0.md` through `prompt_9.md` are empty organizer-supplied files. | Preserve them unchanged and implement against the master orchestration prompt, organizer requirements, and Accepted ADRs. |
| BLK-004 | P2 | Organizer package | CONTAINED | The extracted official CHDD CLI filename is mojibake, while its input-selection test references the intended Cyrillic name. | Import `chdd_model.py` directly through the project adapter; do not rename immutable originals. Methodology tests remain runnable. |
| BLK-005 | P0 surrogate | External data | OPEN | No verified Model Z trajectory label dataset is present. The CHDD package contains only a 50-row instructional example with synthetic well names and a blank template. | Surrogate training and Model Z quality metrics remain unavailable; keep baseline/graph results synthetic-only. |
| BLK-006 | P2 packaging | Local environment | OPEN | Docker CLI is installed but the Docker Desktop Linux daemon is not running. | Dockerfile is provided but image build/runtime validation was not performed here. Native `.venv` execution is verified. |

Blockers are not evidence of failure in independent components. They limit only claims or paths that depend on the missing authority.

# Claims / Evidence Matrix

| Claim | Status | Evidence/source | How to say |
|---|---|---|---|
| 4666.4 OPM | organizer confirmed | published ranking | «официальный validation result» |
| 4678.4 tNavigator | organizer confirmed | published ranking | same |
| 3rd Track 2 | organizer confirmed | published ranking | «3 место по опубликованному ranking» |
| Classical 5102.7/5141.3 | organizer reference | published classical solution | «классический benchmark» |
| MAS has 3 roles | code/docs | `docs/mas-architecture.md`, `src/aios_track2/mas/` | confident |
| MAS improves NPV | **not proven** | matched A/B absent | do not claim |
| LLM does not set final rates | code/docs | SearchPlanCompiler + optimizer boundary | strong claim |
| WellST-v1 integrated | code/artifact | artifact manifest + provider | confident |
| Surrogate is high-fidelity | **false/unproven** | fidelity=provisional_pretrain | do not claim |
| Blind generalization accuracy | **unavailable** | no clean blind metrics | do not claim |
| Official CHDD used | code | OfficialChddAdapter | confident |
| Final local candidate passed constraints | local evidence | final_audit/submission_manifest | «local strict replay passed» |
| Organizer validated final schedule | organizer result | ranking | confident |
| AIOS more stable than classical universally | **not proven** | only one validation case | do not claim |
| AIOS smaller OPM↔tNav spread on this case | arithmetic on official values | 12 vs 38.6 | okay |
| Classical uses finer well-level rates | schedule-level evidence | classical .inc vs SAFE .inc | okay |
| Well 6 caused NPV gap | **not proven** | no matched ablation | do not claim |
| Different injection allocation can change oil response | organizer petroleum lecture | injection response / pressure field | petroleum mechanism |
| Closed contour core works without external LLM | architecture/docs | offline MAS + Docker | okay |
| System scales to any field without retraining | **false** | field-specific surrogate/features | do not claim |
| Architecture is transferable | code/contracts | provider/constraint/domain abstractions | okay |
| Global optimum found | **false** | bounded search | do not claim |

## Evidence hierarchy for defense

1. **Organizer validation** — strongest external evidence.
2. **Exact final submission manifest/audit** — strongest local final evidence.
3. **Strict OPM replay** — local physical evidence.
4. **Surrogate predicted run** — screening evidence.
5. **Historical campaign** — research evidence only.

Never mix values from different levels into one uplift.

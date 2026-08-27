Implement the thin tool-driven MAS layer.

Agents:

1. Field Coordinator
2. Production Planning Agent
3. Injection/PPD Planning Agent
4. Constraint/Safety Agent
5. Economics/Verification Agent

Rules:

- agents communicate with structured schemas
- numerical state is never mutated through natural-language output
- agents call deterministic/numerical tools
- no agent directly invents final well rates
- optimization remains in the numerical optimizer
- CHDD remains in the official deterministic economics subsystem

The Coordinator may:
- request diagnostics
- request candidate optimization
- compare alternatives
- resolve planner conflicts
- request verification
- explain decisions

Create tool schemas and agent prompts separately.

Add an offline deterministic test path that does not require an external LLM.
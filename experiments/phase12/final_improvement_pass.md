# Phase 12 final improvement pass

The remaining attractive change is a broader effective well scope. The width
probe shows that increasing `max_discrete_candidates` from 2 to 16 or 32 only
admits more variants of wells `6` and `76`; it does not solve the scope
bottleneck. Changing `max_selected_wells`, timing, or action families would be
optimizer tuning without physical confirmation.

The low-risk improvement that was justified and implemented is provenance-safe
provider selection in the API, plus tracked candidate replay and audit
evidence. No further high-value, low-risk code change remains before new
strict-OPM evidence. Machine-readable estimates are in
`final_improvement_pass.json`.

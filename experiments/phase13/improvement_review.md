# Final improvement review

The smallest useful improvements were additive and auditable:

1. make run provenance include the checkout revision;
2. prevent local artifact path disclosure at the API boundary;
3. keep inspector metadata resilient to incomplete artifact packages;
4. make the selected-well bottleneck reproducible without running OPM.

No further change is justified in this phase. Widening `max_selected_wells`,
changing timing/action priors, or recalibrating risk requires new physical
evidence and a separate optimizer-tuning decision.

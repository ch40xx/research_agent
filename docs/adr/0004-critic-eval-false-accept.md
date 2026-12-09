# The Critic's headline eval number is its false-accept rate, per model

Ground truth is Labels from a blind labeller that sees only what the Critic sees, never Critic Verdicts or which Claims were perturbed (ADR-0005). The labeller is itself an LLM, so the Watcher's audit is the guard against judge bias: the Labels are used only if the audit agrees. The headline number is the false-accept rate: of the Claims the labels call not supported, the share the Critic still rules supported. It is reported for each model, since anyone can set `CRITIC_MODEL`. The false-reject rate is reported second. "Partly supported" counts as not supported here, because it triggers a revision anyway.

Amended 2026-12-09 (spec review): ground truth was described as "hand-labelled Verdicts, not an LLM judge", which contradicted the labelling protocol in ADR-0005.

## Considered Options
- Plain accuracy: rejected. Most Claims are true, so a lenient Critic scores well while letting false Claims into the Report.
- Cohen's kappa: rejected as the headline. It's harder to explain and still mixes the two kinds of error.

# Eval labels come from a blind Claude labeller, audited by a human, with a held-out split

Same pattern as Project 1's ADR-0006, tightened for this project.

- **Set:** real Claims from a few weeks of Researcher output, plus perturbed copies of true Claims (wrong version, swapped feature, overstated scope). Target about 150 Claims, at least 50 of them not supported.
- **Labeller:** a fresh Claude subagent that sees only what the Critic sees, one Claim and its Evidence. It doesn't know which Claims were perturbed and never sees Critic Verdicts. Each label records its source (model or human), and where both exist the human label wins.
- **Audit:** the Watcher blind-labels a fixed sample of 30 Claims: 15 the model labelled supported and 15 it labelled not supported. Results report the human-vs-model agreement and list the disagreements. Agreement is counted on supported vs not supported, with "partly supported" counted as not supported. The model labels are used only if at least 27 of 30 agree. Below that, no headline number is published: the labeller prompt is fixed and the set relabelled.
- **Split:** one-third dev and two-thirds holdout, with the same share of not-supported Claims in each. Builders iterate on prompts using dev only. The holdout is never used while tuning prompts and is run only to record numbers.
- **File:** the set is one JSONL file with one row per Claim: Claim, Evidence, label, label source, whether it was perturbed, and split. The CLI exports sampled Researcher drafts into it, taken before any Critic Verdict. A fresh subagent writes the perturbed copies. A different fresh subagent does the labelling, so the labeller never learns which Claims were perturbed.
- **No self-grading:** the hosted Critic arm is not a Claude model. If it ever is, the results flag it.

## Considered Options
- The main orchestrating agent labels: rejected. It knows which Claims were perturbed and what the Critic ruled, so its labels would leak the answer.
- Hand-label everything: rejected as the default. It's slow and has to be repeated whenever the set changes, and the audit gives the human check at a fraction of the cost.
- A 50/50 split: rejected. The headline comes from holdout negatives only, and about 25 of them give too wide an error range to compare models.
- Cohen's kappa as the agreement bar: rejected for v1. Raw agreement on a 15/15 sample is simpler to explain, and the balanced sample already limits agreement by chance.
- CLI commands for each labelling step (export, import, perturb, audit): rejected. One file that people edit and the eval reads needs one export command instead of four, and no LLM call site for perturbing.

Amended 2026-12-09 (spec review): the audit threshold, the split ratio and the labelled-set file were added.

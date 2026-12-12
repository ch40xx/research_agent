# Stage 6: Comprehension Test

Target: `.scratch/fresh-labelled-set/spec.md`. FeatureRange 1..55, DetailedRange 56..113. No GoldfishContext, no document standard.
Reviewer: egm-comprehension (read the target only).

## What this proposes

The spec builds a new holdout that no one designing the Critic has seen, so the next Critic gate (the number pre-check) can be scored fairly. The old 107-row holdout is rewritten to dev. Four older weeks of the agent-frameworks Watch are backfilled. Only real Seed-branch Researcher drafts are kept: no Discovery Claims, no perturbed copies, no exact duplicate Claim texts. All of them are appended as holdout. A Watcher-signed rubric (`evals/LABELLING.md`) is written, and a blind subagent labeller uses it to label the fresh rows and relabel dev's model-only rows. The one code change is `labels audit --split`, so a third audit can sample only the fresh holdout. If that audit fails, the rubric gets at most one fix and one re-audit, and the gate goes ahead either way. The milestone ends with one baseline `make eval` on the fresh holdout. Only its aggregate FA/FR counts are looked at, and they set up the next milestone's bar.

## How the existing system works, per this document

`evals/labelled.jsonl` holds 158 rows split into dev and holdout (107 holdout). Each row carries `claim`, `evidence`, `split`, `perturbed`, `model_label`, `human_label` and a resolved `label`/`label_source`. `labels split` produces the resolved label, and a human label wins. About half of the not-supported rows are synthetic perturbed copies, and Discovery Claims repeat across backfilled weeks. `labels audit` samples 15 model-supported and 15 model-not-supported rows that have no human label, with a fixed seed, and refuses if a class is short. `labels agree` scores the Watcher's blind labels against the model labels and overwrites the previous result. A score of 27/30 passes. Both past audits scored 22/30, so no results file has a "headline". `make eval` runs every model in `EVAL_MODELS` on the holdout, writes per-row verdicts plus FA/FR counts to `evals/results/`, and can resume from a checkpoint.

## Findings

No Blockers: the reviewer could paraphrase both ranges, and the steps connect.

### C-1. Major: "headline" is undefined
- Scope: lines 9, 30, 76.
- "Headline" isn't in the glossary list on line 5, yet "headline withheld" is the main consequence of a failed audit. The spec doesn't say whether a headline is a results-file field, the README number, or both, or what step 13 writes to the README if the audit misses.

### C-2. Major: whether `labels agree` reveals disagreements is unstated
- Scope: stories 26 and 28; steps 9-11; line 111.
- A row is read once its model label is seen next to a human one. Step 10 says "don't open the disagreements", but the spec never says whether `labels agree` prints them, or how the Watcher learns pass or fail without opening `audit_result.json`. Step 13 ("numbers from the new results file") has the same problem: that file also holds the per-row verdicts that must never be opened (story 32).
- Orchestrator note (checked in code; the reviewer couldn't see it): `labels agree` prints only `agreed N of 30: passed=True|False` (`cli.py:114`). The disagreement ids go to `evals/audit_result.json` (`labels.py:186`). So the terminal is safe, and the spec only needs to say "read pass/fail from the printed line; don't open `audit_result.json` on a pass".

### C-3. Major: the selection recipe (step 4) depends on facts the spec doesn't state
- Scope: line 69.
- Step 4 doesn't name the export command or what `--n` controls, or where Claims are stored. It also doesn't explain the id format, which it relies on twice: "whose id's end date" and "isn't a Discovery Claim". A reader can't carry out or check the step from the spec alone.

### C-4. Nit: FA/FR and "the rate" are never spelled out
- Story 8's "2.5 points, not 3.4" makes sense only if the rate is false rejects over supported rows, with about 29 supported rows today. That denominator is never stated.

### C-5. Nit: line 15 and line 99 disagree on who sets the bar
- The Solution says the baseline counts "set the bar". Out of Scope says the gate bar belongs to the next milestone. Say that this milestone produces the baseline and the next one sets the bar.

### C-6. Nit: "orchestrator" and "Claude" are undefined roles
- Line 65 heads the steps "Watcher or orchestrator". Only step 3 says who runs it.

### C-7. Nit: the re-audit pool isn't re-checked
- After step 11's relabel, the step 6 pool check isn't repeated, so the re-audit can come up short. This is the same gap as ZO-5 and IC-3 in Stage 5, now found by a third reviewer.

### C-8. Nit: some citations have no link
- ADR-0018, ADR-0019, the critic-details learnings note and "tickets 14 and 17" aren't linked. ADR-0018 carries the argument (13 of 15 rows short, headline withheld).

### C-9. Nit: "read" is defined only in the last section
- The term is used from the title onward but defined only at line 111. Add a one-line definition near the Problem Statement.

Not checked: whether GLOSSARY.md, the ADRs or evals/README.md define the linked terms.

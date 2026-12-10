# Evals

## Building the labelled set (ADR-0005)

Run these in order. Each step reads the file the one before wrote. Row fields: `.scratch/watch-v1/spec.md` > Interfaces > Labelled set.

1. **Export** first drafts from the store (Discovery included, seed 0, before any Critic Verdict):
   `uv run research-agent export --watch NAME --out evals/labelled.jsonl [--n 100]`
   It refuses to overwrite an existing file, so labels are never lost.
2. **Perturbed copies**, by a fresh subagent. It appends rows with `perturbed: true` and `id` `<source id>#p<n>`: wrong version, swapped feature, overstated scope. Target about 150 rows with at least 50 not supported.
3. **Blind labels**, by a *different* fresh subagent that sees only `claim` and `evidence` of each row, never `perturbed` or any Verdict. It fills `model_label` with `supported`, `partly_supported` or `unsupported`.
4. **Split**: `uv run research-agent labels split evals/labelled.jsonl`
   Only rows with no split get one (dev gets a third of each label, rounded down), so re-running after adding rows never moves old ones. Builders tune prompts on dev only.
5. **Audit sample**: `uv run research-agent labels audit evals/labelled.jsonl --out audit.jsonl`
   15 rows the model labelled supported, 15 not supported (partly counts as not). It refuses if either class is short. It samples only rows with no `human_label`, so a repeat audit draws fresh rows.
6. **The Watcher labels `audit.jsonl`** by filling `human_label`, without looking at `model_label`.
7. **Agree**: `uv run research-agent labels agree evals/labelled.jsonl audit.jsonl`
   Human labels go into the set (`label_source: human`) and `evals/audit_result.json` is written. If `passed` is false (under 27 of 30), no headline number is published: fix the labeller prompt and relabel from step 3, then audit again from step 5: the repeat draws 30 fresh rows, never a relabel of the ones already seen.

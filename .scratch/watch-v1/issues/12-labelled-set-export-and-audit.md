# 12: Labelled-set export and audit agreement

**What to build:** The Watcher can:
- turn stored Researcher drafts into a labelled-set file;
- split it;
- draw a blind audit sample;
- check whether the model labels can be trusted.

Perturbing and blind labelling happen outside the CLI. Spec: Evals > Labelled set and Audit; Interfaces > Labelled set. Stories 37–40. ADR-0005.

**Blocked by:** 07.

**Status:** ready-for-agent

- [ ] Row fields are as in Interfaces > Labelled set. A row's `id` never changes.
- [ ] `export --watch NAME --out FILE [--n 100]`:
  - samples version-1 drafts from stored runs, Discovery included, with seed 0;
  - leaves the labels and the split null.
- [ ] `labels split FILE`:
  - gives a split only to rows that have none, so existing splits never change;
  - within each resolved label, dev gets one-third rounded down, and holdout gets the rest;
  - uses seed 0.
- [ ] `labels audit FILE --out AUDIT`:
  - picks 15 rows the model labelled supported and 15 it labelled not supported, with seed 0;
  - writes only `id`, `claim`, `evidence` and an empty `human_label`;
  - refuses, saying why, if a class has fewer than 15 rows.
- [ ] `labels agree FILE AUDIT`:
  - compares supported vs not supported, with "partly supported" counted as not supported;
  - copies the human labels into the set (`label` becomes the human label, `label_source = human`);
  - writes `audit_result.json` next to the set, with `agreed`, `total`, `passed` (at least 27 of 30) and `disagreements`.
- [ ] Reuse Project 1 patterns:
  - the seeded `audit_sample` in `/home/ch40xx/Projects/triage_agent/src/triage_agent/data/label_missing.py`;
  - `label_agreement` in `/home/ch40xx/Projects/triage_agent/src/triage_agent/evals/run_eval.py`.
- [ ] Split, audit pick and agreement are pure functions with direct tests covering:
  - rounding;
  - stable splits;
  - a class with too few rows;
  - "partly supported" counted as not supported.
- [ ] A how-to in `evals/README.md` lists the steps in order:
  1. export;
  2. perturbed copies, by a fresh subagent;
  3. blind labels, by a different fresh subagent that sees only the Claim and its Evidence;
  4. split;
  5. audit;
  6. the Watcher labels the audit file;
  7. agree.

## Contract
- CLI:
  - `uv run research-agent export --watch <name> --out <file> [--n 100]`;
  - `uv run research-agent labels split <file>`;
  - `uv run research-agent labels audit <file> --out <audit>`;
  - `uv run research-agent labels agree <file> <audit>`.
- Row fields, the audit file and `audit_result.json`: Interfaces > Labelled set.

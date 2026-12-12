# Fresh labelled set: what was new and what broke

## New
- A written labelling rubric with worked examples from every disagreement, calibrated on 20 dev rows before the holdout audit (ADR-0021).
- A blind relabel loop: rows shuffled under opaque keys, at most 25 per fresh subagent, labels written back by id.
- `labels audit --split holdout`: an audit certifies only the rows a gate is scored on.

## Numbers
- Yield per week (real first Drafts kept): 10-21: 20, 10-28: 20, 11-04: 24, 11-11: 17; 09-16: 15, 09-23: 23, 09-30: 12, 10-07: 39, 10-14: 24. 25 Discovery rows and 5 duplicate Claims dropped; Discovery found nothing in the first 4 runs.
- Dev flip counts: first rubric 1 supported-vs-not / 11 three-way (98 rows); after the contradiction rule 3 / 21 (17 partly → unsupported). Holdout after the rule change: 1 / 2 (194 rows).
- Calibration 15/20 three-way, 18/20 supported-vs-not. Third audit 26/30 (failed); re-audit 29/30 (passed).
- Baseline: `evals/results/critic-holdout-20261212T100139Z.json`.

## What broke
- The first 4 weeks gave 14 supported rows, short of one 15-row audit class. The current Researcher names a version that the Evidence doesn't state in 55 of 81 Claims (38% in the old set), and the rubric never calls those supported. Fixed by backfilling 5 more weeks.
- `write_audit` keeps the sampling order, so the audit file listed the 15 model-supported rows first: the model label leaked through row position in all three audits. Shuffled by hand for audit 3 and the re-audit; the code fix is a candidate ticket.
- The Watcher's editor pretty-printed both JSONL files; parsed as a stream of objects and rewritten.
- Ollama was OOM-killed loading gemma4:12b mid-eval; the eval resumed from its checkpoints. The resumed results file lists its own checkpoints as dirty files.
- After the failed audit the Watcher wanted to relabel the 4 disagreement rows. Declined: after seeing the model's labels that passes by construction.

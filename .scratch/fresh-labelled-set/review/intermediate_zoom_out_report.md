# Stage 8: Intermediate Zoom Out

Target: `.scratch/fresh-labelled-set/spec.md`, full file (1..113). No edits were applied after Stages 5-7.
Reviewer: egm-zoom-out (zoom-out-standard), given the Stage 5, 6 and 7 reports.

Verdict: Pass with Majors. No Blockers. The spec is at the right altitude. The main scope risk now comes from the earlier findings, several of which add process for problems the code already handles or that belong to the next milestone.

Orchestrator verified: `evals.py:244-246` deletes every per-model checkpoint once a run completes, and `evals.py:103` ignores checkpoint rows whose prompt stamp differs.

## Part A: audit of earlier findings

| id | sev | earlier finding | recommendation |
|---|---|---|---|
| A1 | Major | IC-1, design-1-5, style-1-4 (per-row control) | **Don't add an extraction step.** The results file is aggregate-only, and the checkpoint is deleted on completion, so per-row Verdicts exist only during an interrupted run. Fix the text instead: reword story 32 to "per-row outcomes exist only in the checkpoint during an interrupted run, are deleted on completion, and are never opened"; delete step 12's "delete stale checkpoint" clause (the name is wrong, a stale stamp is ignored anyway, and none exists today); trim line 112 to its first sentence. |
| A2 | Major | ZO-5, IC-3, C-7, design-1-2 (short re-audit) | **One line in step 11** ("a re-audit that refuses for a short class counts as the second miss"), not IC-3's up-front backfill. A refusal already withholds the headline through `headline_blockers` (`evals.py:133-134`). See B1. |
| A3 | Major | design-1-4 (missing-number count) | **Reject.** It runs the next milestone's pre-check on the holdout before its bar is set, which goes against story 1, and it adds a threshold with no basis. |
| A4 | Major | IC-2 (dev calibration round) | **Your call, not a defect.** It adds a labelling round and a sign-off. The spec already has a bounded loop (one fix, one re-audit). |
| A5 | Nit | IC-4 (aggregates-only for all gates), IC-5 (tie-breaker) | **Reject here.** IC-4 is a next-milestone policy or ADR. IC-5 conflicts with ADR-0005 and the row format. |
| A6 | Nit | design-1-6 (end-date assert) | **Reject.** The dates are fixed, F2 shows no overlap, and the id-collision assert is enough. |
| A7 | Nit | design-1-3 (yield per week) | **Reject.** Line 113's stop rule and step 6 already cover a low yield. The F2 counts can go in one sentence. |
| A8 | Nit | structural-1-1/1-2 (Alternatives, Risks) | **Adopt only as consolidation.** Gather the scattered risks into one list. List only the alternatives ADR-0020 doesn't cover. Reject structural-1-9 (story reorder) as churn. |
| A9 | - | ZO-1, ZO-3, C-1, C-2, C-3, C-5, C-9/structural-1-3, style-1-1, style-1-3, design-1-1 (wording only), F4 | **Accept as one-line wording fixes.** For design-1-1, drop the new rules on pre-check design and orchestrator context (next-milestone scope; seeing Claim text isn't "read"). ZO-2 and ZO-4 stay Nits. |

## Part B: new findings

### B1. Major: step 11 always relabels, even when the Watcher was the one who was wrong
- Scope: lines 27, 49, 76.
- ADR-0018 found every earlier disagreement was the Watcher's miss, and it kept the model's labels. An unconditional relabel is the only thing that can shrink the supported pool, so it causes the A2 shortfall.
- Rule: open the disagreements. If the labeller was wrong, revise the labeller-facing rule and relabel. If the Watcher was wrong, revise only the rubric's examples and re-audit without a relabel. Without a relabel, step 6's floor of 30 supported rows guarantees the re-audit's 15.

### B2. Nit: Testing Decisions is heavy for a one-line filter
- Scope: lines 86-93.
- Three cases are enough: a holdout-only sample, an unchanged sample without the flag, and a short-class refusal that names the split. "Every id holdout" and "dev never sampled" repeat each other. Human-label exclusion and argparse `choices` retest existing behaviour.
- ZO-2 still stands: a pre-filtered file plus `labels agree` on the main set needs no code (`audit_sample` sorts by id within the pool, `labels.py:126`).

### B3. Nit: "optional `--split` filter" is ambiguous
- Scope: line 17. Say "an `--split` flag (optional argument)".

Not checked: evals/README.md beyond the protocol section, PROGRESS.md, root README, tests/, `labelled.jsonl` contents.

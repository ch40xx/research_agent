# Spec: Fresh labelled set (an unread holdout)

Status: ready-for-agent

Decision: [ADR-0020](../../docs/adr/0020-read-holdout-becomes-dev.md), which amends [ADR-0005](../../docs/adr/0005-labelling-protocol.md). Terms (Claim, Detail, Evidence, Verdict, Label, Critic, Researcher, Watcher, Seed, Discovery, dev/holdout): [GLOSSARY.md](../../GLOSSARY.md). Labelling protocol and commands: [evals/README.md](../../evals/README.md). Previous gate: [critic-details spec](../critic-details/spec.md).

## Problem Statement

The Watcher wants to gate the next Critic change (the number pre-check: a version or number in a Claim must appear in its Evidence) on a holdout that nobody designing the Critic has seen. The current holdout (107 rows) can't serve: after the Critic Details gate missed, its false rejects and false accepts were opened and used for design (ADR-0019, `docs/learnings/2026-12-11-critic-details.md`). On top of that, both label audits on the current set scored 22/30 against a 27/30 bar (`evals/audit-1_result.json`, `evals/audit_result.json`), so no results file carries a headline. ADR-0018 notes that a third audit can't be drawn from this set: only 13 unaudited rows the model labelled supported remain, and an audit needs 15.

Two things make the current set a weak test for the number pre-check in particular. Half of its not-supported rows are perturbed copies, and one perturbation kind is "wrong version", which a digit check catches for free. And Discovery Claims repeat across backfilled weeks because they come from today's web.

## Solution

Backfill 4 older weeks of the same Watch, keep only real Seed-branch drafts that aren't duplicates, and make every one a holdout row. The old holdout becomes dev. A written rubric, shared by the blind labeller and the Watcher, makes the existing rule explicit ("a version, reason or scope word the Evidence doesn't state makes a Claim partly supported"). The blind labeller labels the fresh rows and relabels dev's model-labelled rows under it. A third audit samples only the fresh holdout. If it fails, there is at most one rubric fix and re-audit, and the next gate runs either way. The milestone ends with one baseline `make eval` on the fresh holdout. Only its aggregate counts are looked at, and they set the bar for the number pre-check gate.

The only code change is an optional `--split` filter on `labels audit`. Every other step is a data or Watcher step with its own acceptance check.

## User Stories

1. As a Watcher, I want the next Critic gate scored on rows nobody designing the Critic has seen, so that a pass means the change generalises and not that it was tuned to the test.
2. As a Watcher, I want the 107 read holdout rows moved to dev, so that the eval's holdout split no longer mixes read and unread rows.
3. As a Watcher, I want earlier holdout results to stay reproducible from git history at their commit, so that moving rows doesn't erase past numbers.
4. As a Watcher, I want every fresh row to be holdout, so that every label I pay for goes where rows are scarce.
5. As a Watcher, I want the fresh rows to be real Researcher drafts only, so that the number pre-check is measured on what the Researcher actually writes and not on synthetic wrong-version copies it catches for free.
6. As a Watcher, I want Discovery Claims left out of the fresh rows, so that Claims already in dev don't reappear in holdout through today's web.
7. As a Watcher, I want exact duplicate Claim texts dropped (against the whole existing file and within the fresh rows), so that one Claim never counts twice or sits in both splits.
8. As a Watcher, I want the fresh rows taken from 4 older weeks (end dates 2026-10-21, 10-28, 11-04, 11-11), so that the holdout has about 40 supported rows and one false reject moves the rate by about 2.5 points, not 3.4.
9. As a Watcher, I want one more older week (end date 2026-10-14) backfilled before any audit if the fresh holdout has fewer than 30 rows the model labelled supported, so that an audit and a re-audit can both be drawn.
10. As a Watcher, I want the selection step written down as a recipe with self-checks, so that I can explain and repeat how the fresh rows were chosen.
11. As a Watcher, I want one written labelling rubric, so that the labeller and I judge by the same text and not by a one-sentence rule each of us reads differently.
12. As a Watcher, I want the rubric to list the kinds of Detail to check (version or number, named feature or API, reason, scope word such as all, default, only, now), so that I check each one and don't judge the Claim as a whole.
13. As a Watcher, I want the rubric to say a Detail counts as stated only if the Evidence says it or directly paraphrases it, never if it can be inferred, so that "plausible" doesn't pass for "stated".
14. As a Watcher, I want the rubric to map Details to labels (all stated → supported, some → partly supported, none → unsupported), so that the three Label values keep their meaning.
15. As a Watcher, I want worked examples in the rubric taken from the 16 old audit disagreement rows (now dev), so that the cases I got wrong before are solved on the page.
16. As a Watcher, I want to edit and sign off the rubric before any labelling starts, so that I can apply it and defend it in an interview.
17. As a Watcher, I want the blind labeller to see only the rubric, the Claim and its Evidence, never which split a row is in, any Critic Verdict or any other label, so that ADR-0005's blindness holds.
18. As a Watcher, I want dev's model-labelled rows relabelled under the rubric, so that tuning on dev targets the same rule the gate measures.
19. As a Watcher, I want every human label kept as it is through the relabel, so that the human label still wins.
20. As a Watcher, I want the relabel's flip count reported (supported vs not, and three-way), so that I can see how much the rubric changed labelling.
21. As a Watcher, I want `labels audit --split holdout` to sample only holdout rows, so that the audit certifies the labels the gate is scored on.
22. As a Watcher, I want `labels audit` without `--split` to behave exactly as before, so that existing commands and tests don't change.
23. As a Watcher, I want an audit short of rows to say which class is short within the split I asked for, so that I know whether to backfill more.
24. As a Watcher, I want the earlier audit files kept under new names before the third audit, so that `labels agree` doesn't overwrite the second audit's result.
25. As a Watcher, I want to label the 30 audit rows blind, from the Claim and Evidence only, so that the agreement count means something.
26. As a Watcher, I want a passing audit's disagreements left unopened, so that no holdout row becomes read; my human label wins on them anyway.
27. As a Watcher, I want a failed audit's disagreements opened to fix the rubric, so that the labeller prompt is fixed for a reason I can name.
28. As a Watcher, I want only the opened disagreement rows moved from holdout to dev, so that rows I only labelled blind stay unread holdout with my human labels.
29. As a Watcher, I want at most one re-audit, drawn from fresh unaudited holdout rows after the rubric fix and relabel, so that labelling stays bounded.
30. As a Watcher, I want the gate to go ahead after a second miss with the headline withheld and the miss written up, so that labelling can't stall the next milestone.
31. As a Watcher, I want one baseline `make eval` on the fresh holdout with only the aggregate FA/FR counts looked at, so that the number pre-check milestone can set its bar before any of its own runs.
32. As a Watcher, I want the per-row baseline verdicts written to the results file but never opened, so that the baseline doesn't make the holdout read.
33. As an interviewer reading the README, I want the labelled set's description and its numbers to match the new composition and come from `evals/results/`, so that what's on the front page is true.
34. As a future reader, I want ADR-0018 to point to ADR-0020, so that its "no third audit possible" line isn't taken as the last word.

## Implementation Decisions

### Code: `labels audit --split` (the one ticket)
- `research-agent labels audit FILE --out OUT [--split dev|holdout]`. With `--split`, the pool is only rows in that split. The existing rules still apply on top: no rows with a human label, 15 rows the model labelled supported and 15 labelled not supported, partly supported counts as not supported, fixed seed.
- Without `--split`, the pool and the sample are identical to today's for the same file.
- If a class is short, it refuses as today. The message names the class and, when `--split` is given, the split.
- Choices match `eval critic --split` (`dev`, `holdout`).
- `labels agree` is unchanged. It still writes the audit result next to the set and overwrites the previous one; the data steps below rename the old one first.

### Data steps (Watcher or orchestrator, in order)
1. **Rewrite the old holdout to dev.** A one-time edit of `evals/labelled.jsonl`: every row with `split: holdout` gets `split: dev`. Check: 158 rows, all dev. Committed on its own.
2. **Rubric.** Claude drafts `evals/LABELLING.md`: the Detail checklist, the stated-or-directly-paraphrased rule, the Details-to-label mapping (story 14), and worked examples built from the 16 rows listed in the two old audit results. The Watcher edits and signs it off. Nothing is labelled before sign-off.
3. **Backfill.** `research-agent run watches/agent-frameworks.toml --end-date D` for D in 2026-10-21, 10-28, 11-04, 11-11, on `main`'s current code. Needs Ollama and the Tavily key, so it's a Watcher step. Each run must exit 0.
4. **Select.** Export every stored Claim of the Watch with `--n` large enough to take all of them, to a scratch file outside `evals/`. Keep rows whose id's end date is one of the 4 new dates and whose id isn't a Discovery Claim. Drop any row whose Claim text exactly matches a row already in `evals/labelled.jsonl`, or an earlier fresh row. Set `split: holdout` and `perturbed: false`, then append to `evals/labelled.jsonl`. The recipe goes in `evals/README.md`, with asserts: no id collides with an existing id, no Discovery ids, every appended row is holdout, and no Claim text appears twice in the file. Print the counts kept and dropped per reason.
5. **Blind label.** A fresh subagent, given only the signed-off rubric and each row's `claim` and `evidence`, fills `model_label` on (a) the fresh rows and (b) dev rows with no `human_label`. Rows with a `human_label` aren't sent. Report the dev flip count: old vs new `model_label`, both supported-vs-not and three-way.
6. **Pool check.** Count fresh holdout rows the model labelled supported with no human label. If fewer than 30, backfill 2026-10-14 and repeat steps 4-5 for that date only.
7. **Resolve.** `research-agent labels split evals/labelled.jsonl`. No row moves (all have a split). This resolves `label` and `label_source`.
8. **Keep old audits.** Rename `evals/audit.jsonl` → `evals/audit-2.jsonl` and `evals/audit_result.json` → `evals/audit-2_result.json` (matching the existing `audit-1` names).
9. **Audit.** `labels audit evals/labelled.jsonl --split holdout --out evals/audit.jsonl`. The Watcher fills `human_label` blind, then `labels agree evals/labelled.jsonl evals/audit.jsonl`.
10. **If passed (≥27/30):** don't open the disagreements. Go to step 12.
11. **If failed:** open the disagreements. Move exactly those rows to `split: dev`. Claude revises the rubric, the Watcher signs off, and the labeller relabels every row with no human label (step 5's rules). Rename the third audit's files to `audit-3*`, then re-audit as in step 9. At most once. If the re-audit misses too, write it up like ADR-0018 (headline withheld) and go to step 12 anyway.
12. **Baseline.** Delete any stale `critic-holdout.checkpoint.jsonl` in `evals/results/`, then `make eval`, which runs every model in `EVAL_MODELS` on the holdout. Look only at the printed and aggregate FA/FR counts. Don't open the per-row outcomes.
13. **Close.** Update the README's labelled-set description and numbers from the new results file. Add a pointer line to ADR-0018 saying ADR-0020 makes a third audit possible. Update PROGRESS.md and add a learnings note.

### Unchanged
- The labelled-set row format, `labels split`, `labels agree`, `export`, the eval code and its rates, and `record-eval-fixture`, which uses its own small fixture set, so no re-record is needed.

## Testing Decisions

- Good tests here check what the CLI does with a labelled file: which ids land in the audit file, what it refuses and why. They don't check how the pool is filtered internally.
- **One seam: the CLI** `research-agent labels audit`. Cases:
  - With `--split holdout`, every sampled id is a holdout row, 15 per class.
  - Dev rows are never sampled, even when dev alone could fill the audit.
  - Without `--split`, the sample is identical to the current behaviour on the same file.
  - With `--split holdout` and a holdout that is short in one class while dev has plenty, it refuses, nonzero exit, and the message names the class and the split.
  - Rows with a human label stay out of the pool within the split.
  - An invalid split value is rejected by argument parsing.
- Unit tests next to the existing `audit_sample` tests cover the split filter on plain rows.
- Prior art: `tests/blackbox/12/test_12.py` (audit block: `full_set`, `cli`) and the `audit_sample` tests in `tests/test_labels.py`.
- The data steps aren't under pytest (user decision). The selection recipe carries assert-based self-checks (step 4), and each step lists its acceptance check.

## Out of Scope

- The number pre-check itself and its gate bar (the next milestone).
- Any change to the Critic or Researcher prompts, or giving the rubric to the Critic.
- Perturbed copies and Discovery rows in the fresh set.
- Export flags (`--since`, `--no-discovery`, `--split`): the selection is one-off.
- A new split name or any eval change for splits.
- Reviewing the baseline's per-row outcomes.
- A third or later audit beyond the one re-audit.
- Fixing Discovery's today's-web behaviour for backfills.

## Further Notes

- Fresh rows come from `main`'s current Researcher (after tickets 14 and 17), so they differ in style from the old set. That's intended: the gate measures today's code.
- A row counts as read once anyone designing the Critic has seen a Critic Verdict on it, or its model label next to a human one (ADR-0020). Labelling it blind doesn't make it read.
- Free OpenRouter daily caps may split the baseline over two days. The eval checkpoint resumes, which is why step 12 deletes only a checkpoint left over from an earlier run.
- Risk: October weeks may have fewer releases per Seed, so fewer rows. Step 6 covers the supported side. If the total fresh rows come to fewer than 60, stop and ask before going on.

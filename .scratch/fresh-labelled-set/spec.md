# Spec: Fresh labelled set (an unread holdout)

Status: ready-for-agent

Decision: [ADR-0020](../../docs/adr/0020-read-holdout-becomes-dev.md), which amends [ADR-0005](../../docs/adr/0005-labelling-protocol.md). Terms (Claim, Detail, Draft, Evidence, Verdict, Label, Critic, Researcher, Watcher, Seed, Discovery): [GLOSSARY.md](../../GLOSSARY.md). The dev and holdout splits: ADR-0005. Labelling protocol and commands: [evals/README.md](../../evals/README.md). Earlier audits: [ADR-0018](../../docs/adr/0018-label-audit-outcome.md). Previous gate: [critic-details spec](../critic-details/spec.md), [ADR-0019](../../docs/adr/0019-critic-marks-details-code-derives-verdict.md), [learnings](../../docs/learnings/2026-12-11-critic-details.md).

## Problem Statement

The Watcher wants to gate the next Critic change on a holdout that nobody designing the Critic has **read**. The next change is the number pre-check: a version or number in a Claim must appear in its Evidence. A row is *read* once anyone designing the Critic has seen a Critic Verdict on it, or its model label next to a human one (ADR-0020). Seeing a row's Claim and Evidence, for example to label it blind, doesn't make it read.

The current holdout (107 rows) is read. After the Critic Details gate missed, its false rejects and false accepts were opened and used for design (ADR-0019). Both label audits on the current set also scored 22/30 against a 27/30 bar. ADR-0018 traced the misses to the Watcher applying the one-sentence rule differently from the labeller. So no results file carries a **headline**: the `headline` field in `evals/results/critic-*.json`, which stays `null` unless a passed `evals/audit_result.json` sits next to the set. A third audit can't be drawn from the current set either: only 13 unaudited rows the model labelled supported remain, and an audit needs 15.

The current set is also a weak test for the number pre-check. 50 of its 115 not-supported rows are perturbed copies, and one perturbation kind, "wrong version", is caught by a digit check by construction.

## Solution

1. Move the 107 read holdout rows to dev.
2. Write a rubric (`evals/LABELLING.md`) that both the blind labeller and the Watcher use. It makes the existing rule explicit ("a version, reason or scope word the Evidence doesn't state makes a Claim partly supported") and extends it to numbers and named features or APIs.
3. Backfill 4 older weeks of the agent-frameworks Watch. Keep only first Drafts of Seed Claims (no Discovery) whose text isn't already in the file, and make every one a holdout row.
4. The blind labeller labels the fresh rows and relabels dev's model-labelled rows under the rubric.
5. The Watcher calibrates on 20 dev rows first. A third audit then samples only the holdout. If it fails, the rubric gets at most one fix and there is at most one re-audit. The milestone continues either way.
6. One baseline `make eval` on the new holdout. Only its aggregate false-accept (FA) and false-reject (FR) counts are read. They inform the bar that the number pre-check milestone sets.

The only package change is a `--split` flag (an optional argument) on `labels audit`. The selection recipe is a self-checked snippet in `evals/README.md`. Every other step is a data step with its own check.

## User Stories

1. As a Watcher, I want the next Critic gate scored on rows nobody designing the Critic has read, so that a pass isn't explained by tuning on the scored rows.
2. As a Watcher, I want the 107 read holdout rows moved to dev, so that the holdout holds only unread rows.
3. As a Watcher, I want earlier holdout results to stay reproducible from git history at their commit, so that moving rows doesn't erase past numbers.
4. As a Watcher, I want every fresh row to be holdout, so that every label I pay for goes where rows are scarce.
5. As a Watcher, I want the fresh rows to be real Researcher Drafts only, so that the number pre-check is measured on what the Researcher writes, not on synthetic wrong-version copies the pre-check catches by construction.
6. As a Watcher, I want Discovery Claims left out of the fresh rows, because Discovery searches the live web when the run executes, not as of the backfilled week, so backfilled weeks repeat Discovery Claims already in dev.
7. As a Watcher, I want exact duplicate Claim texts dropped (against the existing file and within the fresh rows), so that one Claim never counts twice or sits in both splits.
8. As a Watcher, I want the fresh rows taken from 4 older weeks (end dates 2026-10-21, 2026-10-28, 2026-11-04, 2026-11-11). The first set's 4 weeks gave 43 supported real Drafts, so about 40 is the expected count. With about 40 supported rows, one false reject moves the FR rate (false rejects over supported rows) by about 2.5 percentage points, not 3.4 as on 29.
9. As a Watcher, I want one more older week (end date 2026-10-14) backfilled before any audit if the fresh holdout has fewer than 30 model-supported or 30 model-not-supported rows, so that an audit and a re-audit can both be drawn.
10. As a Watcher, I want the selection step written down as a recipe with self-checks, so that I can explain and repeat how the fresh rows were chosen.
11. As a Watcher, I want one written labelling rubric, so that the labeller and I judge by the same text and not by a one-sentence rule each of us reads differently.
12. As a Watcher, I want the rubric to list the kinds of Detail to check (version or number, named feature or API, reason, a scope word such as `all`, `default`, `only` or `now`), so that I check each one and don't judge the Claim as a whole.
13. As a Watcher, I want the rubric to say a Detail counts as stated only if the Evidence says it or directly paraphrases it, never if it can only be inferred, so that "plausible" doesn't pass for "stated".
14. As a Watcher, I want the rubric to map Details to labels (all stated → supported, some → partly supported, none → unsupported), so that the three Label values keep their meaning.
15. As a Watcher, I want worked examples in the rubric taken from the 16 old audit disagreement rows (now dev), so that the cases I got wrong before are worked through in the rubric.
16. As a Watcher, I want to edit and sign off the rubric before any labelling starts, so that I can apply it and defend it in an interview.
17. As a Watcher, I want the blind labeller to see only the rubric, the Claim and its Evidence (never a row's id, end date or split, any Critic Verdict or any other label), with fresh and dev rows mixed in one stream, so that ADR-0005's blindness holds.
18. As a Watcher, I want dev's model-labelled rows relabelled under the rubric, so that later Critic prompt work tuned on dev targets the same rule the gate measures.
19. As a Watcher, I want every human label kept as it is through the relabel, so that the human label still wins.
20. As a Watcher, I want the relabel's dev flip count reported (supported vs not, and three-way), so that I can see how much the rubric changed labelling.
21. As a Watcher, I want `labels audit --split holdout` to sample only holdout rows, so that the audit certifies the labels the gate is scored on.
22. As a Watcher, I want `labels audit` without `--split` to behave exactly as before, so that existing commands and tests don't change.
23. As a Watcher, I want an audit short of rows to say which class is short and in which split, so that I know whether to backfill more.
24. As a Watcher, I want the earlier audit files kept under new names before the third audit, so that `labels agree` doesn't overwrite the second audit's result.
25. As a Watcher, I want to label the 30 audit rows blind, from the Claim and Evidence only, so that the audit measures the model labels against an independent human judgement.
26. As a Watcher, I want a passing audit's disagreements left unopened, so that no holdout row becomes read. My human label wins on them anyway.
27. As a Watcher, I want a failed audit's disagreements opened, so that the rubric is fixed for a reason I can name.
28. As a Watcher, I want only the opened disagreement rows moved from holdout to dev, so that rows I only labelled blind stay unread holdout with my human labels.
29. As a Watcher, I want the relabel after a failed audit to run if and only if the rubric's rule text changed, so that the decision rests on what was edited, not on a judgement of whose label was wrong made after seeing both, and a fix to examples alone doesn't shrink the re-audit pool.
30. As a Watcher, I want at most one re-audit, so that labelling stays bounded.
31. As a Watcher, I want the milestone to go ahead after a second failed audit with the headline withheld and the outcome written up, so that labelling can't stall the next milestone.
32. As a Watcher, I want one baseline `make eval` on the new holdout with only the aggregate FA/FR counts read, so that the number pre-check milestone can set its bar before any of its own runs.
33. As a Watcher, I want the per-row baseline outcomes never opened, so that the baseline doesn't make the holdout read. They exist only in the eval checkpoint while a run is interrupted, and the eval deletes it when the run completes.
34. As an interviewer reading the README, I want the labelled set's description and its numbers to match the new composition and come from `evals/results/`, so that the README is accurate.
35. As a future reader, I want ADR-0018 to point to ADR-0020, so that its "no third audit possible" line isn't taken as the last word.
36. As a Watcher, I want to calibrate on 20 dev rows under the signed-off rubric before the holdout audit, so that the rubric is tested where reading disagreements costs nothing, not first on the holdout.

## Implementation Decisions

### Roles
- **Watcher**: the user. Runs anything needing Ollama, Tavily or OpenRouter, labels audit rows, signs off the rubric.
- **Orchestrator**: Claude in the main session. Drafts the rubric, runs the selection recipe and the CLI commands that need no keys, and passes rows to the labeller.
- **Blind labeller**: a fresh subagent per batch. It sees only what story 17 allows.
- **Builder**: the `/cycle` subagent for the one code ticket.

Every step below names its actor. Everything happens on `cycle/fresh-labelled-set`, with one PR at the end.

### Row ids
Row ids are `<watch>/<end_date>/<claim_id>` (`labels.py:76`), and a `claim_id` is `<branch>-<i>` (`graph.py:161`). The Discovery branch is named `discovery` (`claims.py:9`). So a row is a Discovery row exactly when `id.split("/")[2].startswith("discovery-")`, and its end date is `id.split("/")[1]`.

### Code: `labels audit --split` (the one ticket)
- `research-agent labels audit FILE --out OUT [--split {dev,holdout}]`. The choices match `eval critic --split`.
- `labels.audit_sample(rows: list[Row], split: Literal["dev", "holdout"] | None = None) -> list[Row]`. When `split` is given, the pool is only rows with `r.split == split`, so rows with no split are left out. The existing rules still apply: no rows with a human label or with no model label, 15 rows labelled supported and 15 not supported (partly supported counts as not supported), fixed seed.
- Without `split`, the pool, the sample and the refusal message are byte-identical to today's.
- A short class refuses as today. Without a split the message is unchanged: `audit needs 15 rows the model labelled {name}; the set has {n}`. With a split it is `audit needs 15 rows the model labelled {name}; the {split} split has {n}`.
- `labels agree` is unchanged.
- Files:
  - modify `src/research_agent/labels.py` (`audit_sample`)
  - modify `src/research_agent/cli.py` (the `aud` parser adds `--split`, passed to `audit_sample`)
  - modify `tests/test_labels.py` (unit cases)
  - create `tests/blackbox/fresh-labelled-set-01/` (CLI cases, written by the black-box tester)
  - modify `README.md` (the `labels audit FILE --out AUDIT` line in "Labelled set" gains `[--split dev|holdout]`)
- The ticket must be green on the branch before step 10.

### Data steps (in order)
Commit after every step that writes a file, so that step 13's results file names a commit that pins the exact set.

1. **Old holdout to dev** (orchestrator). Load with `read_rows`, set every `split: holdout` row to `dev`, write with `write_rows`. Check: 158 rows, all dev, and `git diff` changes only `split` values, on 107 lines. Commit.
2. **Rubric** (orchestrator drafts, Watcher signs off). Write `evals/LABELLING.md`: the Detail checklist (story 12), the stated-or-directly-paraphrased rule (story 13), the Details-to-label mapping (story 14), and worked examples from the 16 rows listed in `evals/audit-1_result.json` and `evals/audit_result.json`. Numbers are judged on value, not format: a `v` prefix or `==` doesn't matter (`v1.2.25` = `1.2.25` = `pkg==1.2.25`), but a shortened version is a different version (`1.2` ≠ `1.2.25`). For versions `2` ≠ `2.0`; for plain quantities (`2 retries`, `2.0 retries`) they are the same. Nothing is labelled before sign-off. Signed off 2026-12-12 (user delegated the pick) with one addition to story 14: a core rule, contradicted or missing core Detail (what changed and how) → unsupported, needed to reproduce the 3 kept unsupported perturbed labels. Commit. After step 12 the rubric is frozen: the number pre-check milestone doesn't edit it.
3. **Backfill** (Watcher). For D in 2026-10-21, 2026-10-28, 2026-11-04, 2026-11-11: `uv run --env-file .env research-agent run watches/agent-frameworks.toml --end-date D`, on this branch. The ticket doesn't touch `run`, so the Researcher is `main` at `652e532` (after tickets 14 and 17). Check: each run exits 0 and its Report has no `### Failed` section. A run can exit 0 with some Seeds failed (`cli.py:91-96`). If one has failed, rerun that date.
4. **Select** (orchestrator). Steps:
   - Export with `uv run research-agent export --watch agent-frameworks --out <scratch>/fresh-1.jsonl --n 100000`. Export takes first Drafts only (`labels.py:78`) and refuses an existing `--out`, so every export uses a new file name.
   - Keep rows whose end date is one of the new dates and that aren't Discovery rows (see Row ids).
   - Sort by id. Drop any row whose `claim` exactly matches a row already in `evals/labelled.jsonl` or an earlier kept row.
   - Set `split: holdout` and `perturbed: false` on the rows that remain, then append them with `write_rows`.
   - The recipe goes in `evals/README.md` as a snippet, with asserts: no appended id collides with an existing id, no appended row is a Discovery row, every appended row is holdout, and no appended `claim` matches another appended row or an existing row.
   - It prints the counts kept and dropped per reason.
   - If fewer than 60 rows are kept, stop and ask the Watcher before labelling.
   - Commit.
5. **Blind label** (orchestrator and blind labeller).
   - The rows are (a) every fresh row and (b) every dev row with no `human_label`. Rows with a `human_label` aren't sent.
   - The orchestrator shuffles (a) and (b) into one list with a fixed seed and gives each row an opaque key (`r1`, `r2`, …). The key-to-id map stays in the orchestrator's scratch directory.
   - Each labeller batch is at most 25 rows of `{key, claim, evidence}` plus the signed-off rubric, sent to a fresh subagent. The batch returns one `{key, label}` JSON line per row, with label one of `supported`, `partly_supported` or `unsupported`.
   - A missing or invalid label is sent once more in a later batch. If it fails twice, stop and report it.
   - The orchestrator writes `model_label` back by id with `write_rows`.
   - Flip count: compare dev's new `model_label`s with the step-4 commit (`git show HEAD:evals/labelled.jsonl`, before step 5 is committed), supported-vs-not and three-way. Report it in chat, and later in the learnings note.
   - Commit.
6. **Calibration** (orchestrator draws, Watcher labels; once only).
   - A snippet in `evals/README.md` draws 10 model-supported and 10 model-not-supported dev rows with no human label (fixed seed) into `evals/calibration.jsonl` (`id`, `claim`, `evidence`, `human_label: null`). Not `labels audit --split dev`: dev has only 13 unaudited model-supported rows (ADR-0018), short of its 15.
   - The Watcher fills `human_label` blind under the rubric.
   - The orchestrator compares with `model_label` openly (dev is already read). It doesn't use `labels agree`, which would overwrite `evals/audit_result.json`. Calibration labels stay in `evals/calibration.jsonl` and aren't copied into the set.
   - The orchestrator revises the rubric for each disagreement, and the Watcher signs off. If the rule text changed, step 5 reruns.
   - Report agreement (N of 20) in chat and the learnings note. Commit.
   - Done 2026-12-12: 15 of 20 three-way, 18 of 20 supported-vs-not. Rule text changed (user signed off): any contradicted Detail → unsupported, replacing the core rule; verb-shift examples added. So step 5 reruns on all rows with no human label.
7. **Pool check** (orchestrator). Count fresh holdout rows with no `human_label` by model label: supported and not supported must each be at least 30.
   - If either is short, the Watcher backfills 2026-10-14 (step 3), and the orchestrator repeats steps 4-5 for that date only (`fresh-2.jsonl`).
   - Amended 2026-12-12 (user): the first pool came back 14 supported / 67 not, because the current Researcher states a version that isn't in the Evidence in 68% of fresh Claims. So the Watcher backfills 2026-10-14, 10-07, 09-30, 09-23 and 09-16, and steps 4-5 run once for those dates (`fresh-2.jsonl`). If a class is still under 30 after that, stop and ask.
   - If a class is still short, stop and ask the Watcher.
8. **Label check** (orchestrator). `uv run research-agent labels split evals/labelled.jsonl` moves no row (all have a split). It refuses if any row has no label, which is the check. Expect `split N rows: 158 dev`, where N is the total row count. Commit if `label`/`label_source` changed.
9. **Keep old audits** (orchestrator). `git mv evals/audit.jsonl evals/audit-2.jsonl` and `git mv evals/audit_result.json evals/audit-2_result.json`, matching the `audit-1` names. Commit.
10. **Audit** (orchestrator runs, Watcher labels).
   - Run `uv run research-agent labels audit evals/labelled.jsonl --split holdout --out evals/audit.jsonl`.
   - The Watcher fills `human_label` from `claim` and `evidence` only, not looking at `model_label`.
   - Then run `uv run research-agent labels agree evals/labelled.jsonl evals/audit.jsonl`. Read pass or fail only from its printed line, `agreed N of 30: passed=…`. Don't open `evals/audit_result.json`: it lists the disagreeing ids.
   - Commit.
11. **If passed (≥27/30)**: don't open the disagreements. Go to step 13.
12. **If failed** (orchestrator and Watcher, once only):
    - Open `evals/audit_result.json`. Move exactly the disagreement rows to `split: dev`.
    - The orchestrator revises the rubric for each disagreement, and the Watcher signs off.
    - Relabel if and only if the rubric's rule text changed: step 5 reruns on every row with no human label (with an updated flip count). If only worked examples changed, no relabel.
    - `git mv` the third audit's files to `evals/audit-3.jsonl` and `evals/audit-3_result.json`.
    - Re-run the pool check (step 7) with a bar of 15 per class. A short pool counts as the second failed audit.
    - Otherwise re-audit as in step 10.
    - If the re-audit fails too, or the pool was short, the orchestrator writes `docs/adr/0021-third-label-audit-outcome.md` in ADR-0018's form (headline withheld). Then go to step 13.
13. **Baseline** (Watcher).
    - `git status --porcelain` must be empty. Then run `make eval`, which runs every model in `EVAL_MODELS` on the holdout.
    - If a free OpenRouter daily cap stops it, run `make eval` again the next day. It resumes from `evals/results/critic-holdout.checkpoint-<model>.jsonl`.
    - Never open those checkpoint files: they hold per-row outcomes.
    - When the run completes, the eval deletes them and writes `evals/results/critic-holdout-<timestamp>.json`, which holds only aggregates.
    - Read FA/FR from its `results.<model>.false_accept` and `false_reject` (`{k, n, rate}`). Commit it.
14. **Close** (orchestrator).
    - `README.md` "Results":
      - a new baseline table from step 13's results file;
      - the set description (holdout: fresh real Drafts from the backfilled weeks; dev: 158 plus any moved rows);
      - the "Label check" paragraph with the third audit's outcome;
      - one line keeping the 2026-12-10 table's results file as the earlier baseline on the old holdout (now dev);
      - the Detail Critic line saying it was measured on the old holdout.
    - `evals/README.md`: rewrite steps 2-5 to match ADR-0020 for new rows. No perturbed copies; split set to holdout at selection; the labeller gets `evals/LABELLING.md`; the audit uses `--split holdout`. Add the step 4 recipe.
    - `docs/adr/0018-label-audit-outcome.md`: add `Amended 2026-12-xx (ADR-0020): a third audit is drawn from the fresh holdout.`
    - `docs/PROGRESS.md`.
    - `docs/learnings/<date>-fresh-labelled-set.md`: yields per week, flip counts, audit outcome.

### Unchanged
- The labelled-set row format, `labels split`, `labels agree`, `export`, the eval code and its rates. `record-eval-fixture` also stays as it is: it uses its own small fixture set (`tests/fixtures/labelled.jsonl`), so it needs no re-record.

## Testing Decisions

- Good tests here check what the CLI does with a labelled file: which ids land in the audit file, what it refuses and why. They don't check how the pool is filtered internally.
- **One seam: the CLI** `research-agent labels audit`. Cases:
  - With `--split holdout` on a file where dev alone could fill the audit, every sampled id is a holdout row, 15 per class.
  - Without `--split`, the audit file is identical to the current behaviour on the same file.
  - With `--split holdout` and a holdout short in one class while dev has plenty, it refuses with a nonzero exit, and the message names the class and `holdout split`.
- Unit tests next to the existing `audit_sample` tests in `tests/test_labels.py` call `audit_sample(rows, split=...)` on in-memory rows, and keep the existing no-split message assertions passing.
- Prior art: `tests/blackbox/12/test_12.py` (audit block: `full_set`, `cli`) and the `audit_sample` tests in `tests/test_labels.py`.
- The data steps aren't under pytest (Watcher decision). The selection recipe carries assert-based self-checks (step 4), and each step lists its check.

## Alternatives Considered

- **Pre-filter a holdout-only file and run `labels audit` on it**, with no code change (`labels agree` takes the main set as its file). Rejected: it's a hand step that every later audit repeats. The flag is a few lines, matches `eval critic --split`, and is tested.
- **Fix only the labeller prompt, no shared rubric.** Rejected: ADR-0018 found the misses on the Watcher's side, so the Watcher needs the same text.
- **No calibration, rely on step 12's one fix.** Rejected: both earlier audits failed on the Watcher's side, and a failed holdout audit costs the headline and moves rows out of holdout. Calibration on dev costs 20 labels and no holdout rows. Its limit: dev rows come from the older Researcher.
- **Backfill 2026-10-14 up front.** Rejected: it spends a run and labelling on a contingency. Step 7 adds it only when needed.
- **Move per-row eval outcomes out of the repo after the baseline.** Not needed: the results file is aggregate-only, and the eval deletes the checkpoint when the run completes.
- **A code-computed count of fresh rows with a number missing from their Evidence.** Rejected: it would run the gated change on the holdout before its bar is set.

## Risks & Mitigations

- **October weeks have fewer releases, so there are fewer rows.** Step 4 stops under 60 rows; step 7 adds 2026-10-14 when a class is short.
- **The third audit fails like the first two.** The shared rubric (step 2) targets the cause, and step 6 tests it on dev first. Step 12 allows one fix, relabelling only when the rule text changes, and the milestone continues either way (story 31).
- **The re-audit pool comes up short.** Step 12 re-checks the pool and counts a short pool as the second failed audit.
- **Someone reads holdout outcomes by accident.** Read pass/fail only from the `labels agree` printed line, read FA/FR only from the aggregate results file, and never open checkpoint files.
- **The labeller infers the split from the id.** It never sees ids (step 5).
- **A free OpenRouter daily cap splits the baseline over two days.** The checkpoint resumes, and the clean-tree check stops a dirty-tree baseline.

## Out of Scope

- The number pre-check itself and its gate bar (the next milestone).
- Any change to the Critic or Researcher prompts, or giving the rubric to the Critic.
- Perturbed copies and Discovery rows in the fresh set.
- Export flags (`--since`, `--no-discovery`, `--split`): the selection is one-off.
- A new split name or any eval change for splits.
- A rule for how later gates may use this holdout (for example aggregates only after a miss, or a cap on gates per holdout). That belongs to the next milestone or an ADR.
- A tie-breaker labeller for audit disagreements (it conflicts with ADR-0005's human-label-wins rule).
- Opening the baseline's per-row outcomes.
- A third or later audit beyond the one re-audit.
- Fixing Discovery's live-web behaviour for backfills.

## Further Notes

- Fresh rows come from `main` at `652e532` (after tickets 14 and 17), so they may differ in style from the old set. That's intended: the gate measures the current Researcher.
- The existing set's end dates are 2026-11-18, 11-25, 12-02 and 12-09. The new dates don't overlap them, so no id collides and no Release appears in both splits by week.

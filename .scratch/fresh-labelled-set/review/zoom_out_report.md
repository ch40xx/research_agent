# Stage 5: Initial Zoom Out Review

Target: `.scratch/fresh-labelled-set/spec.md` (full file, lines 1-113)
GoldfishContext: GLOSSARY.md, docs/adr/0005, 0018, 0020, evals/README.md, .scratch/critic-details/spec.md, docs/learnings/2026-12-11-critic-details.md, src/research_agent/labels.py
Reviewers: egm-zoom-out (zoom-out-standard), egm-inventive-catalyst (Mode: REVIEW)

## Zoom Out (egm-zoom-out)

Verdict: Pass with one Major. No Blockers. The spec targets the root cause (unseen rows plus a shared rubric for the human-vs-model disagreement), reuses existing commands, and the runbook level of detail fits because the data steps' checks replace pytest.

### ZO-1. Major: `evals/README.md` will still describe the protocol ADR-0020 replaces
- Scope: data steps 4 and 13; Unchanged (line 81).
- The spec adds the selection recipe to `evals/README.md` but leaves its existing steps alone: step 2 still makes perturbed copies, step 4 runs `labels split` (which puts a third of new rows in dev), step 3 doesn't mention the rubric, and step 5 doesn't mention `--split holdout`. Step 13 doesn't update `evals/README.md` either.
- Fix: in step 13, rewrite the `evals/README.md` protocol to match ADR-0020: real Seed drafts only, holdout at selection, labeller gets `evals/LABELLING.md`, and the audit uses `--split holdout`.

### ZO-2. Nit: `labels audit --split` has a zero-code alternative
- Scope: Code section; stories 21-23.
- `labels agree` looks audit ids up in whatever set file it is given (`labels.py:173-186`). So filtering holdout rows into a scratch file and running `labels audit` on that file gives the same audit with no code change.
- The flag is still defensible: it's a few lines, it matches `eval critic --split`, it's tested, and later audits reuse it. This is a judgement call, not a defect.

### ZO-3. Nit: step 7 (`labels split`) is redundant
- `labels agree` already resolves `label` and `label_source` (`labels.py:184`), and `audit_sample` reads only `model_label`. Step 7's only real effect is to refuse unlabelled rows (`labels.py:106-107`). Either name it as that check, or drop it.

### ZO-4. Nit: the reason to relabel dev is weak for the next gate
- Scope: step 5(b); stories 18-20.
- The next gate is a deterministic digit pre-check, so there's little prompt to tune on dev. The relabel is cheap, but the spec should say whether it's needed now or only for later Critic prompt work.

### ZO-5. Nit: the re-audit can come up short of rows
- Scope: steps 6 and 11; story 29.
- After step 11's relabel and the move to dev, fewer than 15 unaudited supported rows may be left. Fix with one line: a re-audit short of rows counts as a miss.

Not checked: results file contents, PROGRESS.md, root README.

## Inventive Catalyst (egm-inventive-catalyst)

### IC-1. Major: "holdout stays unread" rests on discipline alone
- Scope: step 12; stories 31-32.
- Per-row baseline verdicts are committed to `evals/results/`, and the checkpoint keeps per-row outcomes too. Agents designing the next Critic grep `evals/`, and one search makes the fresh holdout read (ADR-0020's definition).
- Resolution (Extraction): after the baseline, move the per-row part and the checkpoint out of the working tree, and keep only the aggregate FA/FR counts and the commit in `evals/results/`. Also state a rule: agents never read per-row holdout outcomes.
- Liabilities: one more artifact or manual step. A code option (aggregate-only output) would break "eval code unchanged".

### IC-2. Major: the first real test of the rubric spends holdout
- Scope: Solution; steps 9-11.
- Both earlier audits scored 22/30, and ADR-0018 traced the gap to how the Watcher applied the rule, so failure is likely. Story 15's worked examples don't test this, because the Watcher already knows those 16 answers.
- Resolution (Preliminary Action): add a calibration round on dev between steps 5 and 9. The Watcher labels a small sample of unaudited dev rows blind under the rubric, compares them openly (dev is already read), and fixes the rubric there.
- Liabilities: extra Watcher labelling time. Dev rows come from the older Researcher, so calibration may not fully transfer. One more sign-off.

### IC-3. Major: a re-audit refusal has no branch (same issue as ZO-5)
- Scope: steps 6 and 11.
- The pool check runs only before the first audit. A stricter rubric after step 11 can leave fewer than 15 supported rows, and then `labels audit` refuses. A refusal is neither a pass nor a "second miss".
- Resolution (Beforehand Cushioning): either backfill 2026-10-14 up front in step 3, or re-run the pool check after step 11 and treat a short pool as the second miss.
- Liabilities: an extra backfill run, more labelling, and possibly a third OpenRouter day. Treating a refusal as a miss reaches "headline withheld" without an audit.

### IC-4. Major (advisory, may belong in ADR-0020): the next gate miss burns this holdout too
- Scope: Problem Statement; Further Notes; ADR-0020.
- The next miss will tempt the same per-row reading. The spec already uses the fix for the baseline (aggregates only). Dev is now 158 rows, so the old reason for reading holdout (dev at n=14 was noise) is gone.
- Resolution (Inversion): the holdout answers pass/fail on aggregates for every gate, including after a miss. Diagnose misses from dev only. Cap how many gates one holdout may judge before it's refreshed.
- Liabilities: no per-row diagnosis of a holdout miss. Failure modes found only in fresh drafts may not show on dev. Aggregate queries still leak slowly, hence the cap.

### IC-5. Nit: in a passing audit, unopened disagreements keep the weaker label
- Scope: story 26; step 10.
- ADR-0018 found the Watcher wrong on all 16 earlier disagreements, yet "human label wins" puts those labels into scored rows. One wrong supported label moves FR by about 2.5 points at around 40 supported rows.
- Resolution (Intermediary): a blind tie-breaker who isn't designing the Critic.
- Liabilities: it goes against ADR-0005, a model tie-breaker's errors would correlate with the labeller's, and `label_source` would need a third value (a schema change the spec rules out).

Not checked: whether the four new week windows overlap existing weeks (reworded duplicates); what `make eval` writes per row (IC-1 relies on stories 31-32).

## Cross-check
- ZO-5 and IC-3 are the same gap, found independently by both reviewers. It's the most solid finding.
- ZO-1 is a doc edit with no trade-off.
- IC-1, IC-2 and IC-4 each add process or a rule. They need the user's call.

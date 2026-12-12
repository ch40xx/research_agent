# Stage 9: Implementation Readiness Test (round 1)

Target: `.scratch/fresh-labelled-set/spec.md`, DetailedRange lines 56..113
Reviewers: egm-implementation-readiness (implementation-readiness-standard), egm-codebase-details (implementation-readiness-standard), egm-style. All 3 completed.

Verdict: not ready. 2 Blockers (the same error, found by two reviewers), about 10 distinct Majors.

Orchestrator check (counts only): `evals/labelled.jsonl` has 0 duplicate claim texts and 14 Discovery rows. So codebase-1-M4's fear that the whole-file dedup assert fails on existing rows doesn't hold today.

## Blockers

### R-B1. Step 12 and story 32 describe eval output the code doesn't produce
- Reviewers: codebase-B1, style-1, readiness-N3. Same as Stage 8 A1.
- `make eval` prints only the results path (`cli.py:157`) and progress lines (`evals.py:117-123`). The results file is aggregate-only (`evals.py:214-242`). Per-row outcomes exist only in the per-model checkpoint while a run is interrupted, and it's deleted on success (`evals.py:244-246`).
- So "look only at the printed counts" can't be done, and story 32 contradicts line 81 ("eval code unchanged").
- Fix: read FA/FR from `results.<model>.false_accept/false_reject` in the results file (safe, no per-row data). Reword story 32. Add: never open `evals/results/critic-holdout.checkpoint-*.jsonl` during an interrupted run.

### R-B2. Step 12's checkpoint name never exists
- Reviewers: codebase-B2, readiness-M4, style-2.
- The real names are per model: `critic-holdout.checkpoint-<model with / and : → _>.jsonl` (`evals.py:250-256`). A literal delete does nothing. A guessed glob on day 2 deletes day 1's resume.
- Fix (Stage 8 A1): drop the delete clause. Stale rows are ignored by the stamp check (`evals.py:103`), old holdout ids leave the split in step 1, and none exists today.

## Majors

| id | reviewers | scope | finding | fix |
|---|---|---|---|---|
| R-M1 | readiness-M1, codebase-M1 | 59-61, 85-93 | `audit_sample`'s signature and the refusal message are left open. Tests match `"the set has 14"` (`test_labels.py:78-86`). | Pin `audit_sample(rows, split=None)`. Keep the no-split message byte-identical. With a split, use `...; the {split} split has {n}`. Rows with `split: None` are left out when a split is given. |
| R-M2 | readiness-M2, codebase-M2 | whole | No file list. CLI test location is open (blackbox/12 vs a new blackbox/18). `README.md:47` and `evals/README.md` step 5 don't show `--split`. "PROGRESS.md" is really `docs/PROGRESS.md`. The learnings path isn't named. | Add a file list with create/modify/rename for code, tests, docs and data. |
| R-M3 | readiness-M3, codebase-M6, style-6 | 70 (step 5) | The blind labelling procedure is unspecified. **Ids leak the split**: fresh end dates ≤ 11-11, old ≥ 11-18. Batch order leaks it too. The spec doesn't cover the handover, the label mapping back, the batch size or the output format, saving the old dev labels for the flip count (Row forbids extra fields, `labels.py:31`), or where the flip count goes. | Send opaque per-call keys, not ids; shuffle fresh and dev rows into one stream; the orchestrator writes labels back through `write_rows`; old labels come from the step-1 commit in git; the flip count goes to the learnings note. |
| R-M4 | readiness-M5 | 65-78 | No commit points. `make eval` records `git.commit`/`dirty` (`evals.py:148-151`), so a dirty tree makes the baseline unreproducible. Step 9 needs `--split` merged first. | Commit after each data-writing step. Require a clean tree before step 12. "Ticket merged before step 9." |
| R-M5 | readiness-M6, codebase-N3, style-3 | 71, 76, 113 | Shortfall branches: still under 30 after the 10-14 backfill; the not-supported class never checked; the re-audit pool after the relabel; the "<60 total" rule lives in Further Notes. | Put every check into the numbered steps with an action. The re-audit refusal counts as the second miss. Combine with Stage 8 B1 (relabel only if the labeller was wrong). |
| R-M6 | readiness-M7, codebase-M3, style-4/5 | 69 (step 4) | The Discovery predicate, the export command and `--n` aren't given. Export takes first Drafts only (`labels.py:78`). Export refuses an existing `--out` (`labels.py:69-70`), so step 6's repeat needs a new path. | State id format `watch/end_date/<branch>-<i>` and the predicate `id.split("/")[2].startswith("discovery-")`. Write the full command with a scratch path and an `--n` bigger than the first-Draft count. |
| R-M7 | codebase-M5 | 68 (step 3) | "Exit 0" is a weak check: partial Seed failures still exit 0 (`cli.py:91-96`). The code loads no `.env`, so the command needs `uv run --env-file .env`. | Also check the report has no failed Seed branches. Write the full `uv run --env-file .env research-agent run ...` command. |
| R-M8 | readiness-M8, style-7, codebase-M2 | 76, 78 (step 13) | README scope is open: replace or keep the old baseline table, the "Label check" paragraph, and whether `evals/README.md` gets the ADR-0020 protocol. The step 11 write-up target isn't named. | Name each section and what it says. Rewrite `evals/README.md` steps 2-5 (ZO-1). The failure write-up becomes a Consequences paragraph in ADR-0020, or a new ADR-0021 (pick one). |
| R-M9 | readiness-M9 | 66, 72 | Step 1 has no method. Step 7 has no expected output. | Step 1: via `read_rows`/`write_rows`, check 158 dev and other fields unchanged (diff shows only `split`). Step 7: expect `split 158+k rows: 158+k dev`… or drop it (Stage 5 ZO-3). |
| R-M10 | style-8 | 65-78 | Actors are named inconsistently (Watcher, orchestrator, Claude, subagent, labeller), and 7 steps name none. | One term per role, and an actor on every step. |
| R-M11 | codebase-M4 | 69 | The "no Claim text twice in the file" assert may fail on existing rows. | Checked: 0 dups today. Still scope it to the appended rows against the file and each other, which is cheaper to reason about. Downgrade to Nit. |

## Nits
- `uv run` prefix missing in steps 3, 4, 9, and `research-agent` missing in step 9.
- "An earlier fresh row" needs an order: keep the first by id.
- Pool rules leave out the `model_label is None` exclusion (`labels.py:124`).
- "(user decision)" → "Watcher decision" (glossary Avoid list).
- "One seam: CLI" vs the unit tests on `audit_sample`: name the parameter (R-M1 covers this).
- "Open" is used as a term of art; move the "read" definition up (also C-9).
- Line 110: "differ in style" → "may differ". Pin "main's current code" to a commit.
- `audit-3*` → exact names. "At most once" is a fragment.
- `labels agree` unchanged is stated twice (63, 81).
- FA/FR unexpanded; "new results file" → "the results file step 12 writes".
- The ADR-0018 pointer wording should follow ADR-0005's `Amended <date> (...)` form.

## Checked and accurate (both code reviewers)
158 rows = 107 holdout + 51 dev; 16 distinct old disagreement ids; no id collides with the new dates; `audit-1*` naming exists; `agree` overwrites `audit_result.json`; 27/30 with `total == 30`; `eval critic --split` choices; `make eval` runs `EVAL_MODELS` on holdout; `record-eval-fixture` uses its own fixture; the store replaces a run per (watch, end_date); `labels split` moves no row that already has a split; the checkpoint resumes.

## Round status
Not clean: Blockers and Majors are unsettled.

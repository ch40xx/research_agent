# Resolution of Stages 5-9 (one pass, applied 2026-12-12)

Applied to `spec.md` and `docs/adr/0020-read-holdout-becomes-dev.md` line 3. Stage 8's accept/reject audit was used as the triage key.

## Applied
| finding(s) | change |
|---|---|
| R-B1, A1, IC-1, design-1-5, style-1-4, C-2 | Story 33 now says per-row outcomes live only in the checkpoint during an interrupted run. Step 12 reads FA/FR from the results file's aggregates and never opens `critic-holdout.checkpoint-*.jsonl`. Pass/fail is read from the `labels agree` printed line only. |
| R-B2 | The bogus "delete stale checkpoint" clause is removed; step 12 names the real per-model checkpoint name. |
| ZO-5, IC-3, C-7, design-1-2, R-M5, B1 | Story 29 and step 11: relabel only if the labeller got a disagreement wrong. The pool is re-checked before the re-audit, and a short pool counts as the second failed audit. Step 6 checks both classes, with an action if still short. The <60 stop is moved into step 4. |
| R-M3 | Step 5: opaque keys, fresh and dev rows shuffled together, batches of ≤25 for a fresh subagent, a JSON line format, one retry, write-back via `write_rows`, flip count from git. |
| R-M1 | `audit_sample(rows, split=None)` signature and both refusal messages pinned. |
| R-M2 | File list for the ticket. Blackbox dir `tests/blackbox/fresh-labelled-set-01/`. README audit line. `docs/PROGRESS.md` path. Learnings path. |
| R-M4 | Commit after every writing step; a clean tree before `make eval`; the ticket green before step 9; one branch, one PR. |
| R-M6, C-3 | New "Row ids" section with the Discovery predicate. Full export command, `--n 100000`, a new file name per export, first Drafts only. |
| R-M7 | Step 3: `uv run --env-file .env`, plus a check that the Report has no `### Failed` section. |
| R-M8, ZO-1 | Step 13 names each README section, rewrites `evals/README.md` steps 2-5, and names ADR-0021 as the failure write-up target. |
| R-M9, ZO-3 | Step 1 method and diff check. Step 7 is renamed as the label check, with its expected output. |
| R-M10, C-6 | Roles section; every step names its actor. |
| structural-1-1/1-2, A8 | Alternatives Considered and Risks & Mitigations sections, built from material already in the spec and the reviews. |
| C-1 | "Headline" defined in the Problem Statement. |
| C-9, structural-1-3, design-1-1 | "Read" defined in the Problem Statement; story 1 uses it. |
| style-1-1, design-1-10 | dev/holdout points to ADR-0005, not the glossary. |
| style-1-2, design-1-7 | "Half" → 50 of 115. The Discovery reason moved into story 6, explaining the live-web behaviour. |
| style-1-3 | The rubric "makes explicit and extends". |
| design-1-8 | The Problem Statement gives ADR-0018's cause. |
| design-1-9 | The rubric's number rule decides on value; the rubric is frozen after step 11. |
| design-1-3, A7 | Story 8 gives the basis (43 supported from the first set's 4 weeks). |
| C-4, C-5, structural-1-5/1-6/1-7, B3, style nits | FA/FR expanded, the FR rate defined, the baseline "informs" the bar, links added, full ISO dates, `--split` wording, story 26 template, "by construction", "failed audit" vs "miss", "Watcher decision", "may differ", `audit-3` exact names. |
| F4 | ADR-0020 line 3: "dev has 158 rows after this rewrite". |
| B2 | Testing cut to 3 CLI cases plus unit tests. |

## Declined (recorded in Alternatives or Out of Scope)
- IC-2 dev calibration round: the user's call; left out, with the reason in Alternatives.
- IC-3 up-front 10-14 backfill, IC-1 extraction step, design-1-4 missing-number count: in Alternatives.
- IC-4 aggregates-only policy for later gates, IC-5 tie-breaker: in Out of Scope.
- design-1-6 end-date assert: Further Notes records the non-overlap instead.
- structural-1-4 Goals section, structural-1-9 story reorder: churn.
- ZO-2 zero-code alternative: in Alternatives; the flag is kept.
- ZO-4 dev relabel justification: story 18 reworded to "later Critic prompt work".
- R-M11 whole-file dedup assert: checked, 0 dups today. The assert is scoped to appended rows anyway.

## Not re-reviewed
No second review round was run after these edits.

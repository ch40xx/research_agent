# Stage 7: Critic Review (round 1)

Target: `.scratch/fresh-labelled-set/spec.md`, FeatureRange lines 1..55
Reviewers: egm-design (feature-spec-standard), egm-structural (feature-spec-standard), egm-style. All 3 completed.
GoldfishContext: same 8 files as Stage 5.

## Orchestrator fact checks (from code and data, done after the reviews)
- **F1. The committed results file holds only aggregates.** `evals/results/critic-*.json` has `headline`, `reason` and per-model `false_accept`/`false_reject` = `{k, n, rate}`. Per-row Verdicts are only in the checkpoint `evals/results/critic-<split>.checkpoint-<model>.jsonl` (`cli.py:142`, `evals.py:250`), which is untracked (`git ls-files evals/results` lists only the `.json` files) but not gitignored. Story 32 ("per-row baseline verdicts written to the results file") is therefore wrong, and step 12's file name `critic-holdout.checkpoint.jsonl` doesn't match the real per-model names.
- **F2. Existing end dates:** 2026-11-18 (65 rows), 11-25 (44), 12-02 (25), 12-09 (24). The new dates 10-21..11-11 don't overlap them.
- **F3. "Headline"** is a results-file field (`headline`, `reason`). On the last holdout run it was `None` with reason "label audit failed: 22 of 30 agree, need 27 of 30".
- **F4. ADR-0020 line 3** says "dev already has 158 rows". Today dev has 51 (`labelled.jsonl`: 107 holdout, 51 dev), and 158 is the total after the rewrite.
- **F5.** The `labels agree` terminal shows only `agreed N of 30: passed=…` (`cli.py:114`). The disagreement ids go to `evals/audit_result.json`.

## Findings

| id | sev | reviewer | scope | finding |
|---|---|---|---|---|
| design-1-1 | Major | design | 7, 21, 45-46 | "Nobody has seen" contradicts the audit: the Watcher, who designs the Critic, hand-labels 30-60 holdout rows. Use ADR-0020's "read" definition. Admit audited rows are seen but not read. Add a rule that pre-check design choices (normalisation, tolerated formats) come from dev only. Say whether the orchestrator keeps fresh row text out of its own context. |
| design-1-2 | Major | design | 29, 49 | Story 9's "30 supported rows → audit and re-audit" holds only if labels don't change. A stricter rubric after a failed audit can flip rows, so the re-audit refuses. Re-check the pool after the relabel, for both classes. (Same issue as ZO-5, IC-3, C-7.) |
| design-1-3 | Major | design | 28-29 | "About 40 supported rows from 4 weeks" has no stated yield per week. A stricter rubric, the newer Researcher and quieter October weeks all push it down, and it's unknown whether Seed fetches reach releases 6-8 weeks back. |
| design-1-4 | Major | design | 11, 25-28 | Nothing shows the holdout will hold the cases the pre-check changes: real not-supported rows with a number missing from their Evidence. Proposal: one code-computed aggregate count (no Verdicts), with a minimum. |
| design-1-5 | Major | design | 7, 15, 25-27, 52 | "Never opened" is the only control on per-row baseline Verdicts in a committed file. See F1: the committed file is aggregate-only, and the per-row data is in an untracked checkpoint. That shrinks the risk, but the spec still needs to be fixed. (Same issue as IC-1.) |
| design-1-6 | Major | design | 9, 15, 25-28 | Backfilled weeks may overlap existing weeks and leak reworded near-duplicates. See F2: no overlap. Add a self-check to step 4 that no new end date appears among existing ids. |
| design-1-7 | Nit | design | 11 | "Half … perturbed" is about 41-43% (50 of 115 across the set). The Discovery point is a reason for story 6, not a weakness of the current set. |
| design-1-8 | Nit | design | 9, 15 | The Problem Statement doesn't say why the audits failed (ADR-0018: the Watcher's misses under the agreed rule), so the rubric looks unmotivated. |
| design-1-9 | Nit | design | 11-16, 32 | Claude drafts the rubric and will also design the pre-check. The rubric's number rule should decide numeric paraphrase on meaning, and the rubric should be frozen before pre-check design starts. |
| design-1-10 | Nit | design | 5, 15, 22, 53 | GLOSSARY has no dev/holdout. "Read", "Seed-branch" and "interviewer" are undefined. |
| design-1-11 | Nit | design | out of range | ADR-0020 line 3, "dev already has 158" (F4). |
| structural-1-1 | Major | structural | whole doc | No "Alternatives Considered" section. Not covered by ADR-0020: `--split` vs pre-filtering, rubric vs labeller-prompt fix, 4 weeks, one re-audit cap. |
| structural-1-2 | Major | structural | whole doc | No "Risks & Mitigations" section. Risks are scattered (line 113, line 112, story 30, step 11). |
| structural-1-3 | Major | structural | 1, 22, 46, 48, 52 | "Read"/"unread" is used before its definition at line 111. (Same as C-9, design-1-10.) |
| structural-1-4 | Nit | structural | whole doc | No Goals/Non-Goals section. Out of Scope covers non-goals, which matches the house template. |
| structural-1-5 | Nit | structural | 51 | FA/FR not expanded. |
| structural-1-6 | Nit | structural | 9, 54 | ADR-0018/0019 and the learnings note aren't linked. |
| structural-1-7 | Nit | structural | 28, 68 | Short dates ("10-28") mixed with full ISO dates. |
| structural-1-8 | Nit | structural | 46 | Story 26 adds a clause after "so that". |
| structural-1-9 | Nit | structural | 21-50 | Story order doesn't follow data-step order (rubric stories after backfill; story 24 among the code stories). |
| structural-1-10 | Nit | structural | 15 | The Solution is one dense branching paragraph. |
| style-1-1 | Major | style | 5 | Says GLOSSARY defines dev/holdout. It doesn't (ADR-0005 does). |
| style-1-2 | Major | style | 11, 26 | The Discovery point doesn't explain how it weakens the current set. "Today's web" is vague: it means a live search at run time, not as of the backfilled week. |
| style-1-3 | Major | style | 15 vs 32 | Line 15 says the rubric "makes the existing rule explicit" (version, reason, scope word). Story 12 adds "number" and "named feature or API", so it extends the rule. That matters for story 20's flip-count reading. |
| style-1-4 | Major | style | 52 | "Never opened" blocks reading the aggregates from that same file. Use "per-row outcomes never inspected". See F1: the per-row data is in the checkpoint. |
| style-1-5..14 | Nit | style | various | "Half" → 50 of 115; "for free" → "by construction"; one name for digit/number pre-check; "miss" overloaded (gate vs audit); "same Watch" unnamed; "Seed-branch drafts"; "only code change" vs the recipe script; story 1 "generalises" overclaims; story 2 "mixes" (holdout is all read today); story 8's "rate" unnamed; vague "so that" clauses (15, 25, 33); rubric vs "labeller prompt"; "fresh" overloaded; scope words unquoted; "verdicts" lowercase. |

## Clusters (same issue from several reviewers)
1. **Re-audit pool can come up short.** ZO-5, IC-3, C-7, design-1-2. Five independent hits across Stages 5-7.
2. **Per-row holdout data control.** IC-1, design-1-5, style-1-4, C-2. Smaller than the reviewers feared (F1), but the spec text is wrong about where per-row data lives.
3. **"Read" defined too late; glossary pointer wrong.** C-9, structural-1-3, design-1-10, style-1-1.
4. **Missing standard sections** (Alternatives, Risks). structural-1-1/2, design out-of-range.
5. **Sizing basis.** design-1-3, design-1-4. Both need data the spec doesn't give.

## Round status
Not clean: unsettled Majors remain. Resolution goes to egm-resolve.

# Consolidated review: number-pre-check spec (uninterrupted run, 2026-12-12)

Split: FeatureRange = lines 1-50 (to User Stories end), DetailedRange = Implementation Decisions onward. Reviewers: zoom-out, inventive catalyst (Stage 5); comprehension (6); design, structural + style (7); implementation readiness, codebase details (9; codebase details failed on a rate limit and was re-run on the revised spec); intermediate zoom-out on the revised spec (8).

## Applied (spec revised)

| # | Sev | Finding (source) | Action |
|---|-----|------------------|--------|
| 1 | 🔴 | No Alternatives Considered (structural, design) | Section added, incl. the hosted Critic and a Researcher fix as rejected-for-now |
| 2 | 🟡 | No Risks section; small-number weakness unstated (structural, design) | Risks and Mitigations added |
| 3 | 🟡 | No Goals; bars unexplained, baseline FR missing (structural, comprehension, design) | Goals section with bar rationale and both baselines |
| 4 | 🟡 | Number rule reinvented; comma rule asymmetric (zoom-out, readiness) | Reuse the `critic-details-miss` tokenizer: tokenize both texts, set membership; dev numbers unchanged (76/117, 1/45) |
| 5 | 🟡 | Checkpoint stamp change undefined and clashes with `prompt_sha256` (zoom-out, readiness, comprehension, inventive) | Pre-check runs before the checkpointed loop; stamp unchanged; story removed |
| 6 | 🟡 | Check order among guard reasons unstated (comprehension, readiness) | Number rule runs only when the existing guard finds nothing; `guard_reason` signature unchanged (zoom-out) |
| 7 | 🟡 | Live week has no decision rule (zoom-out, design, inventive) | Informational, with a reaction fixed in advance (Known limits entry) |
| 8 | 🟡 | Red replay test vs "tickets green" (design, readiness) | Expected-failure marker with reason until step 4 re-records |
| 9 | 🟡 | Live-week command and count sources missing (readiness, comprehension) | Exact command and store table per count |
| 10 | 🟡 | Holdout peeking possible since the rule is free (design) | Story 18 + Ship gate step 1 |
| 11 | 🟡 | Version info lost from Reports? (design) | Checked: Claims render under their Release tag heading; stated in Risks |
| 12 | 🟡 | Undefined terms: guard, branch, revision round, dropped vs withdrawn, FA/FR (comprehension, design, style) | "Words used here" block, checked against the code |
| 13 | 🟡 | Uncalibrated "most" in Problem Statement (style, design) | Counts from ADR-0019 and ADR-0021 |
| 14 | 🟡 | Stories mixed three kinds and repeated the gate (structural, zoom-out) | Grouped under H3s; gate stories reduced |
| 15 | 🟢 | Exact reason text, `rejected_supported` meaning, revert scope, `make eval` invocation (readiness) | Pinned |
| 16 | 🟢 | Interviewer role, "whole number", hedges, mixed reference formats, long H1 (style, structural) | Fixed |

## Declined

- Map number words and strip leading zeros (inventive #3): more rules and a small FA risk for a case not seen on dev; stays out of scope and in Risks.
- Pre-registered numeric tripwire that blocks the merge (design #4): no baseline to set it from; replaced by a fixed reaction that doesn't block.
- Move Known limits / Project 2 close-out out of the spec (zoom-out #5): the user asked this milestone to settle "Project 2 done", so the close-out stays in the Ship gate.

## Round 2 (Stage 8 intermediate zoom-out, Stage 9 codebase details re-run), applied

- dropped vs withdrawn used consistently; fixed live-week reaction removed (informational, numbers next to the Researcher-versions limit); duplicated holdout-peeking text, Branch entry and Non-goals pointer cut; replay handling stated once.
- Test fakes that trip the rule (eval labelled-set helper, black-box 06) may have their fake data changed, never assertions.
- Live week: back up the gitignored local Report, load `.env` (Tavily), count Researcher calls excluding Highlights (`merge`), revision rounds = max version - 1 (lower bound).
- Eval: rule imported from the guard module, outcomes merged in set order, `pre_check` over the split's rows; eval replay test recomputes expected scores with the pre-check, no re-record.
- Scope stated in words (guard, graph guard step, evals, their tests).

# Spec update decisions (from the review)

These decisions settle the findings in `intermediate_zoom_out_report.md`. They were made with the user on 2026-12-09 and applied to `spec.md`, `GLOSSARY.md` and the ADRs in one pass.

| # | Topic | Decision | Rejected alternative |
| :- | :- | :- | :- |
| 1 | Guard rejection (C3) | The guard sends the Claim back for revision. Line 107 changes to match. | Dropping at once. That would lose true Claims over copy slips by a 9B model. |
| 1b | Revise rounds (C4) | At most 2 revisions, so a Claim is checked at most 3 times. | One revision. Lines 20, 36, 70 and 80 already said 2. |
| 2 | Budget split (C5) | Even split, rounded down. Leftover units go one each to Seeds, in the order the Watch file lists them. A Seed with no Releases gets no branch. Fetching Releases doesn't count against the budget. The token cap counts only the Researcher's tokens, per branch. Every external call has a timeout. | A shared leftover pool: results would depend on which branch finishes first, and budget tests become flaky. It's the upgrade path in ADR-0013. |
| 3 | Version numbers (C10) | Code renders each Seed Claim under its Release tag. The Researcher doesn't state versions. | A header from code in the Critic's input (changes ADR-0003, ADR-0009 and the labelling protocol). A version matcher (needs a tag parser). |
| 4 | Discovery overlap (C11) | Discovery's prompt gets the Seed list. Code drops Discovery Claims whose Source is in a Seed's repo. | Accepting the overlap. An LLM dedupe step at merge (a fifth LLM call site). |
| 5 | Discovery recency (C11) | The section is renamed "Found this week", and the spec states that publish dates aren't checked. Discovery Claims can still be Highlights. | Requiring a date in the Evidence (would drop most valid Claims). Reading page date metadata (a new and unreliable component). |
| 6 | Verdict values (S6 #4, ZO#2) | Keep three values. "Partly supported" counts as not supported everywhere. | Two values. That changes ADR-0003, ADR-0004 and the glossary, and takes away the model's hedge option. |
| 7 | Eval split (C14) | One-third dev, two-thirds holdout, with the same share of not-supported Claims in each. Counts (k of n) are shown beside every rate. | 50/50 (gives a noisier headline). Growing the set (contradicts ADR-0005's targets). |
| 8a | Label agreement (C14) | The audit sample is 15 Claims the model labelled supported and 15 it labelled not supported. At least 27 of 30 must agree. Below that, no headline number is published, and the labeller is fixed and the set relabelled. | Kappa of at least 0.7 (one more concept to explain). Zero misses on not-supported Claims (could force repeated relabelling). |
| 8b | Window and pre-releases (C28) | UTC, by publish time, start excluded and end included. Drafts and pre-releases are excluded. | Including pre-releases (their notes duplicate the final release's and dilute coverage). |
| 9 | Replay keys (C29) | Stable keys: Web by operation plus Seed and window, URL, or query; LLM by branch, role and turn. Responses are stored, never requests. MCP is dropped from replay. | A hash of the request (every prompt edit breaks the recordings). A hand-written LLM script (no real model output in CLI tests). |
| 10 | Labelling workflow (S6 #7, ZO#7) | One labelled-set file (JSONL). The CLI keeps a single export command. A fresh subagent writes the perturbations, a different one labels, and the user adds the audit labels. | Four or five CLI helper commands (more to test, plus an LLM call site to generate perturbations). |

## Applied with Stage 8 defaults (not asked)

- C2 security: fetch only http(s) URLs to public hosts. Page text is cut to a fixed limit. The GitHub token goes only to the GitHub API. Evidence reaches the Critic as delimited data.
- C6 failure handling: the footer names each failed branch with its error kind. A Critic error counts as not supported. A re-run replaces the old run only after it finishes. The exit code is non-zero only when no Report was written.
- C9 guard definitions: Evidence is matched against the text the Researcher was shown. A Claim whose Source URL wasn't fetched is rejected. Normalisation covers whitespace, quote and dash characters, and markdown.
- C15: MCP search returns only supported Claims that appeared in a Report.
- C7: the footer lists each dropped Claim with its last reason.
- C8: Highlights are three Claim IDs, and code copies their text.
- Wording fixes: C19 through C30.
- S6 #12: Highlights selection and the summary use the Researcher's model.

## Moved out of the spec

- The build-process note (old line 134) now lives in `docs/PROGRESS.md` under Open questions.

## Stage 8 re-audit fixes (applied 2026-12-09, user chose "apply all 8")

1. Budget: the token cap is split evenly across all branches, Discovery included. After a cap is hit, drafted Claims still get their checks and revisions (at most 2), but those revisions can't fetch or search.
2. Failure placement: a failed fetch or search goes back to the Researcher as a tool error. A Critic error is recorded as "unsupported" for that one Claim. A branch fails only on its Releases fetch or a Researcher model error, and it keeps the Claims already supported.
3. ADR-0003 and ADR-0004 amended: ground truth is Labels from the blind labeller, audited by the Watcher.
4. Replay keys: calls after the merge use the branch name `merge`. Eval calls are keyed by (model, labelled-set row).
5. Guard: a Release's GitHub page counts as shown. For Claims sourced from linked pages, the Release tag isn't checked.
6. Re-run: a re-run that writes no Report leaves the old one in place.
7. Highlights: unless selection returns three distinct IDs of supported Claims, the Report has no Highlights.
8. Wording: "the user" changed to "the Watcher". A guard rejection or Critic error is recorded as "unsupported".

The re-audit cap is reached. Anything left open goes to `/to-tickets` and the Stage 9 review as an accepted trade-off.

## Stage 9 resolution (2026-12-09)

All findings were accepted through the interactive breakdown, except Issue 8 (no per-ticket file lists), which was confirmed with no change. Ticket 02 was split two ways into 02a and 02b. The decisions below are in `goldfish_review_report.md`, each with its rejected alternative:
- D1: the default end date is yesterday (UTC).
- D2: the Researcher submits its Claims through a `submit_claims` tool.
- D3: Claim IDs are `<branch>-<n>`.
- D4: revisions are batched, one call per round per branch.
- D5: each branch is a subgraph inside one wrapper node.
- D6: an LLM semaphore in the client.
- D7: no Report when every Seed fails.
- D8: in the eval, a parse failure counts as wrong in both rates.
- D9: the Watcher records the replay fixtures live.
- D10: the hosted eval model is the Watcher's choice.
  - Picked 2026-12-10: `openrouter:meta/muse-ember-1.1:free`. Rejected: paid OpenAI/Mistral (user wants free), Gemini/Gemma (same family as gemma4), free models without strict structured outputs.

The spec gained an `## Interfaces` section.

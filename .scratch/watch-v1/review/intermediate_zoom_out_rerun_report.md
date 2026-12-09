# Stage 8 re-audit: Intermediate Zoom Out on the edited spec

- **Target:** `.scratch/watch-v1/spec.md`, lines 1–197, after the decisions in `decisions.md` were applied.
- **Reviewer:** `egm-zoom-out`, with the zoom-out standard. It completed.
- **Context given to the reviewer:**
  - `GLOSSARY.md`
  - ADRs 0001–0015
  - `zoom_out_report.md`
  - `intermediate_zoom_out_report.md`
- **Re-audit cap:** this is the single allowed re-audit. Findings left open after this round are recorded as accepted trade-offs.
- **Verdict:** approve after three one-sentence fixes. The edits added no scope creep.

---

ZOOM-OUT INTERMEDIATE RE-AUDIT (Mode: REVIEW): /home/ch40xx/Projects/research_agent/.scratch/watch-v1/spec.md, lines 1-197

**Review status: complete.** I read the persona, the zoom-out standard, the whole spec, both earlier reports, GLOSSARY.md and ADR-0001 to ADR-0015.

**Context check:** passes. Lines 9 and 13 still state the goal and the reason for it.

## Overall verdict

**Approve after three one-sentence fixes (findings 1 to 3). The edits added no scope creep.**

- **The edits stayed narrow.** Each one maps to an item the intermediate report accepted. I found no new setting, component or abstraction.
- **One change came out simpler than the earlier proposal.** For C11, the edit dropped the "date in Evidence" rule. Line 102 now calls the section "Found this week", and line 189 puts date checking out of scope. That is simpler than my own earlier proposal and matches ADR-0009.
- **Most earlier Major findings are resolved**, each in about one sentence:
  - C3, C4, C7, C8 (with ADR-0010 and the glossary amended)
  - C5 (in part), C6, C9, C10, C14, C15, C29
  - the "partly supported" collapse rule and the labelled-set file
  - the security clauses
  - the status and open-items cleanup
- **Two earlier Majors are only partly resolved.** Those are findings 1 and 5 below. Finding 2 is a new contradiction that the edit introduced. Finding 3 is an ADR the edit left behind.

## Findings

**1. Severity: Major. The budget's stop conditions still have two gaps.**
- **Affected scope:** lines 42, 70, 101, 102, 170; ADR-0013 line 3.
- **Simplicity rationale:** Line 70 says "these limits are the graph's stop conditions", but a builder has to guess two of them.
  - **Discovery has no token share.** Line 70 gives Discovery 3 searches and 8 fetches, then says the token cap "is split the same way", across the Seeds only. Discovery has its own Researcher (line 102). Its token share could be zero, unlimited, or something the builder makes up.
  - **Revisions after a token hit aren't covered.** A revision is a Researcher call (lines 35, 101), so it spends Researcher tokens. Line 70 and ADR-0013 explain why Critic calls may run past a hit, but say nothing about revisions. The catalyst's earlier Major finding (IC#2) named this case: "any revisions spend past the cap". C5 fixed only the Critic part. The budget-hit test (line 170) doesn't pin either behaviour.
- **Fix:** one clause each. This doesn't bring back the rejected reservation schemes.
  - Count Discovery as one more branch in the even token split.
  - Say that revisions after a hit still run, limited to 2 per Claim like Critic calls, and can't fetch or search. The cap then limits drafting.
  - The other choice, dropping the Claim at the hit, brings back the drop-at-once behaviour that ADR-0012 rejected because a 9B model makes copying slips.

**2. Severity: Major. Which failures fail one Claim and which fail a whole branch now contradict each other. The edit introduced this.**
- **Affected scope:** lines 28, 100, 103, 122, 172-173.
- **Simplicity rationale:**
  - Line 100 (new) says a Critic error counts as not supported, which is a Claim-level outcome.
  - Line 103 (new) says a branch "fails (rate limit, bad page, model error)" and ends. A Critic error is a model error, so the two lines disagree.
  - "Bad page" is the bigger risk. Researchers follow links, and line 70 gives every call a timeout. Read literally, one broken or slow link kills a whole Seed section. Releases are often linked to PRs and docs that 404 or time out.
  - Line 103 also doesn't say whether a failed branch's already-supported Claims are published.
- **Fix:** one sentence saying where each error lands. This is not the rejected C6c text about how errors are caught.
  - A failed fetch or search goes back to the Researcher as a tool error.
  - A Critic error counts as not supported (line 100).
  - A branch fails only when its Releases fetch or its Researcher's model call fails.
  - A failed branch keeps the Claims that were already supported, since they were checked.

**3. Severity: Major. ADR-0003 and ADR-0004 contradict the labelling design the spec now states.**
- **Affected scope:** spec lines 13, 54-55, 147, 154-158; ADR-0003 line 3; ADR-0004 line 3.
- **Simplicity rationale:**
  - The C20 fix made line 13 honest: "model labels checked on a human-labelled sample". Lines 156-158 and ADR-0005 agree.
  - ADR-0004, which line 147 cites as the authority for Evals, still says "Ground truth is hand-labelled Verdicts, not an LLM judge, so the eval doesn't inherit judge bias".
  - ADR-0003 still calls the factuality eval "the support rate against hand-labelled Verdicts". ADR-0004 replaced that with the false-accept rate.
  - Story 45 (line 61) makes the ADRs part of what an interviewer reads. ADR-0004's stated reason argues against the design that was actually chosen.
  - This is the same pattern as C8 ("amend in the same edit, or the spec contradicts its own ADR").
- **Fix:** amend one sentence in each ADR, with an "Amended" line as was done for ADR-0005 and ADR-0010.
  - ADR-0004: ground truth is blind-labeller labels audited by the user (ADR-0005).
  - ADR-0003: the headline number is the false-accept rate (ADR-0004).

**4. Severity: Nit. Replay keys don't cover calls made outside a branch.**
- **Affected scope:** lines 85, 105-112, 133, 152, 176.
- **Simplicity rationale:** The LLM key is (branch, role, turn). Two kinds of call have no branch.
  - **The three calls after the merge** (selection, summary and summary check) have no branch to key on.
  - **The eval command** runs the Critic on three models. Seam 2 drives it against a replay directory (line 176), but the key has no model and no row. The three models' recordings would overwrite each other, and the test would pass silently with one model's answers.
- **Fix:** one clause. The post-merge calls use a fixed branch name such as "merge", and eval calls are keyed by (model, labelled-set row).

**5. Severity: Nit. The guard's path for Release-sourced Evidence is underspecified.**
- **Affected scope:** lines 59, 92, 95, 97, 153; ADR-0012 line 5.
- **Simplicity rationale:**
  - **Literal reading rejects Release Claims.** Line 97 rejects a Claim whose Source URL "wasn't fetched in this run". Release notes come from the Releases operation, not from Fetch. Read literally, every Release-sourced Seed Claim fails, and those are the main path. Line 95 implies the intent but doesn't state the rule.
  - **One accepted sentence was never added.** C13's accepted fix said to state that the Release tag is unchecked when a Seed Claim's Evidence comes from a linked PR or docs page. That sentence is missing. Without it, a Claim tagged with the wrong Release can still count that Release as covered. ADR-0012's "catches a Claim tagged with the wrong Release" is true only for Release-sourced Evidence.
- **Fix:** two clauses.
  - A Release's Source URL is its GitHub Release page, and it counts as shown.
  - For Claims sourced from a linked page, the named Release isn't checked.

**6. Severity: Nit. The re-run safety claim overstates what the rule guarantees.**
- **Affected scope:** lines 22, 128, 174.
- **Simplicity rationale:**
  - Line 128 says "a failed re-run never destroys a good Report". But a re-run where every Seed is rate-limited still finishes, writes a Report and exits 0 (line 128), so it replaces a complete Report.
  - The test at line 174 depends on what "failed" means.
  - I am not re-raising run history; the earlier round rejected it. This is a wording fix only.
- **Fix:** "a re-run that writes no Report leaves the old one in place."

**7. Severity: Nit. The Highlights selection has no rule for bad IDs.**
- **Affected scope:** lines 38, 112, 116, 171.
- **Simplicity rationale:** Code copies the stored text for whatever IDs the model returns. If the model returns an ID of an unsupported or dropped Claim, unchecked text reaches the top of the Report, which breaks ADR-0010. The same happens with duplicate IDs.
- **Fix:** one clause. Unless selection returns three distinct IDs of supported Claims, the Report has no Highlights.

**8. Severity: Nit. Terminology drifts from the glossary.**
- **Affected scope:** lines 128, 137, 158; GLOSSARY lines 44 and 53-55; ADR-0012 line 3.
- **Simplicity rationale:**
  - The new Watcher entry says to avoid "user", but lines 137 and 158 say "the user".
  - ADR-0012 gives a guard rejection "the Verdict 'not supported'". That isn't one of the three Verdict values in the glossary. The spec's "counts as not supported" (lines 97 and 100) is fine.
  - Line 128 stores every Verdict, so say which value is stored for a guard rejection or a Critic error ("unsupported" plus its reason).

## Limits of this review
- **Reuse is unverified.** No code exists (a search found no `*.py` files), and Project 1 wasn't supplied. Reuse of its LLM client, test fakes and metrics could not be checked.
- **Earlier findings checked only through the intermediate report.** `decisions.md`, the Stage 6 and Stage 7 reports, README.md and CLAUDE.md were not supplied, so I didn't read them. I checked the status of C1 to C30 only through the intermediate report's summary.
- **Library behaviour not checked.** I make no claims about LangGraph Send, fastmcp or Tavily.

I skipped the files listed above. Findings 1 and 2 are the ones a builder will run into in the first slice, so fix them before handoff.

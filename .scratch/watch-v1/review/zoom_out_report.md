# Stage 5: Initial Zoom Out Review

- **Target:** `.scratch/watch-v1/spec.md`, the full file (lines 1–137). It's reviewed as a feature spec only, with no implementation range.
- **Context given to reviewers:** `GLOSSARY.md` and `docs/adr/0001`–`0011`.
- **Reviewers:** `egm-zoom-out` (with the zoom-out standard) and `egm-inventive-catalyst` (Mode: REVIEW). Both ran in fresh contexts. Neither had code to inspect, because no `src/` exists yet.
- **False compromise:** the catalyst found 8. "No false compromise detected" does not apply.

## Where the reviewers overlap

Two reviewers working independently flagged each of these. Settle them first.

| Topic | Zoom-out | Catalyst | Shared point |
| :--- | :--- | :--- | :--- |
| Budget gaps | #4 | #1, #2 | Nothing says whether the Releases API calls count against the 30 fetches. The token cap has no default, no per-branch rule, and conflicts with "drafted Claims still go to the Critic". |
| A failed Seed looks like a quiet week | #5 | #5 | The footer and the store have no place to record a failed branch. Coverage counts a failed Seed as covered. |
| Highlights: "up to three" vs exactly three | #8 | #8 | Lines 13, 38 and the glossary say "up to three". Lines 40, 82, 84 and 110 mean exactly three or none. Have code copy the Highlighted text instead of asking the LLM to quote it. |
| Evidence guard copying slips | #9 (Nit) | #3 (Major) | Keep the guard. Exact matching may reject honest quotes that a 9B model mangled. Fixes, in order of strength: normalise markdown, snap to the closest substring, or cite passage IDs. |

The rest were raised by one reviewer only. Zoom-out raised #1 (record/replay keyed by prompt hash), #2 (three-way Verdict), #3 (MCP exposes unsupported Claims), #6 (Discovery overlaps the Seeds), #7 (labelling helpers in the CLI), #10 (coverage computed twice) and #11 (status says "ready-for-agent" too early). The catalyst raised #4 (the Critic can't check version numbers), #6 (model swapping between phases) and #7 (re-runs destroy history).

---

## Reviewer 1: egm-zoom-out

ZOOM-OUT REVIEW: /home/ch40xx/Projects/research_agent/.scratch/watch-v1/spec.md

I read the persona, the zoom-out standard, the whole spec (lines 1-137), GLOSSARY.md and ADRs 0001 to 0011.

Context check: passes. The goal is clear: a weekly Report on the agent-framework ecosystem where every Claim is backed by a quoted passage from a real Source. So is the reason: LLM summaries invent facts, and the user wants a measured false-accept rate (lines 9, 13).

Verdict: no blockers. Approve after the Major changes below. The core design is lean and fits the ADRs:
- The ports are a small boundary (lines 72-74).
- Fan-out and merge are plain code (lines 76, 82).
- The Evidence guard is a cheap check in plain code (line 78).
- The Critic sees each Claim on its own (line 79).
- Runs start only from the CLI, and MCP only reads (lines 88-90).
- Out of Scope is well defined (lines 119-130).
- The spec stays at the right level of detail for a spec. I found no real drop into code-level detail.

Line 135 asks for a challenge on three items added while writing:
- Evidence guard: keep it.
- Even budget split: keep it, but fix the budget gaps in finding 4.
- Record/replay: narrow it (finding 1).

1. Severity: Major
Scope: record/replay, lines 63, 88, 92, 104, 114, 135, 136
Rationale: Replay looks up recorded responses by a hash of each request. For LLM calls, the request includes the prompt text. Line 136 plans prompt tuning, so every prompt edit will produce requests with no recording, and replay will fail loudly. Seam 2 tests would then break even when behaviour has not changed. That contradicts line 104, which says tests never check prompt strings. Re-recording needs a live run, and live web results change each week, so the stored fixtures keep drifting.

The mechanism is also wider than needed:
- The MCP tests already use a seeded store (line 114). They never need replay, so story 47 (line 63) overstates its purpose.
- Seam 1 already has a scripted LLM fake that answers by role and turn (line 105).

Simpler options:
- Replay only the Web port, keyed by stable keys: Seed plus window, URL, or query. Prompt edits do not change these.
- For the CLI seam, load the same role-and-turn LLM script from a file instead of hashing requests.
- Alternatively, check whether an existing HTTP record/replay library fits before writing a custom recorder. I did not verify any library's API.
- Consider moving the record and replay options off the user-facing run command (line 88), since they are a testing concern.

2. Severity: Major
Scope: three-valued Verdict, lines 34, 79, 95, 55, 97 (ADR-0003, ADR-0004, ADR-0005)
Rationale: "Partly supported" behaves exactly like "unsupported" everywhere:
- Both trigger a revision (line 80).
- Both count as not supported in the eval (line 95).
- Neither appears in a Report.

The reason text already tells the Researcher whether to narrow the Claim or find better Evidence (line 35), so the third value adds nothing. It does add risk. Story 39 (line 55) reports how often the human and the model labeller agree, and ADR-0005 says the labels are not used if agreement is low. The line between "partly" and "unsupported" is fuzzy, so agreement on three values will be lower than on two, and the label set could fail the audit over a difference that changes no number. A two-value verdict is also an easier call for a small local model with reasoning turned off.

Fix: use supported / not supported plus a reason. If the three values stay, state that agreement and every metric are computed on the two-value collapse.

3. Severity: Major
Scope: MCP search Claims by Verdict, lines 51, 86, 90 (ADR-0010)
Rationale: The store keeps dropped Claims (line 86), and search can filter by Verdict (line 90). That lets any MCP client pull unsupported Claims, including ones the guard rejected for invented quotes. Those come back with a field labelled "Evidence" and a Source URL. This conflicts with ADR-0010 (no unchecked text) and with story 35's own reason, "answer follow-up questions from checked material."

Nothing in the spec needs MCP access to failed Claims. Debugging can read SQLite directly.

Fix: search_claims returns only supported Claims that appeared in a Report, and the Verdict filter is dropped. This is smaller and safer.

4. Severity: Major
Scope: budget, lines 42-43, 70, 74
Rationale: Two parts of the budget are undefined.
- The Releases call: line 74 says all three Web operations count against the budget, including the per-Seed Releases call. That call is plain code, runs before fan-out (line 76), and fits none of the listed budget types (line 70). If it counts as a page fetch, 6 of the 30 fetches are gone before any Researcher starts. ADR-0002 describes the budget as the Researcher's step limit, so the Releases call should not count.
- The token cap: it has no default, no stated split across branches, and no rule for whether Critic and Highlights calls count. If Critic calls count and the cap is hit, either drafted Claims go unchecked (breaking ADR-0010) or they are not "still sent to the Critic" as line 70 promises (breaking ADR-0008). Simplest fix: the cap counts Researcher tokens only, per branch like searches and fetches. Critic and Highlights calls are already limited by the number of Claims times three, plus two.

The even split itself is the simplest choice and needs no coordination between branches, so keep it. Splitting in proportion to each Seed's Release count would cost the same code if footers ever show busy Seeds running short. That change can wait until it shows up.

5. Severity: Major
Scope: what the Report shows when something fails, lines 9, 28, 40, 84, 111
Rationale: The problem statement asks to "see what was dropped and why" (line 9). The footer (line 84) lists dropped Claims, budget hits and uncovered Releases, but not a failed Seed or Discovery branch (story 12, line 28). In an unattended cron run, a Seed that failed on a rate limit looks the same as a quiet week. A summary dropped by the Critic (line 40) also disappears without a note.

Fix: one footer line per failed branch, naming the error kind, plus "summary failed check" when that happens. Add one assertion to the existing test at line 111.

6. Severity: Major
Scope: Discovery, lines 13, 29-30, 70, 76
Rationale: Nothing says how Discovery avoids writing Claims about the six tracked Seeds. For example, a third-party blog post about a LangGraph release could end up under "New this week," which breaks story 14's goal of telling tracked projects from new arrivals (line 30).

Discovery is also the only branch that no metric measures (ADR-0009), yet it takes 3 of the 10 searches and 8 of the 30 fetches. Fix:
- State the overlap rule in one sentence. One option: give Discovery the Seed list, and have plain code drop its Claims whose Source is a Seed's repo. The other is to accept overlap and say so.
- Build Discovery as the last slice, which fits line 136.

7. Severity: Nit
Scope: labelling helpers in the CLI, lines 53, 55, 82, 88, 97
Rationale: Four helper commands are only needed while building the eval set: export for the labeller, generate perturbations, and export and import of the audit sample. Making them product CLI commands enlarges the CLI and leaves them untested, since Seam 2 covers only the run and eval commands. A single labelled-set file (Claim, Evidence, label, label source, split) that people edit and the eval reads would replace the export and import commands. They could be scripts outside the CLI.

The spec also does not say how "generate perturbed Claims" works. "Swapped feature" and "overstated scope" (ADR-0005) need an LLM or a person, but line 82 claims a complete list of LLM call sites. Say who produces the perturbations.

8. Severity: Nit
Scope: Highlights, lines 13, 38, 40, 82, 84, 110
Rationale: If the selection call returns three Claim IDs and plain code renders their text, "word for word" is guaranteed, and the check behind line 110 is no longer needed.

The wording is also inconsistent. "Up to three" (lines 13, 38, also in the glossary) conflicts with "fewer than three means no Highlights" (lines 40, 84), so the rule is really "exactly three or none." Say "three."

9. Severity: Nit
Scope: Evidence guard, lines 32, 78
Rationale: Keep the guard. It is the cheapest check in the design. One risk: normalising whitespace only may reject honest quotes from Release notes when a small model drops markdown symbols such as backticks or link brackets. That would use up revision rounds. The first thin run will show whether it happens. If it does, normalise markdown symbols too.

10. Severity: Nit
Scope: release coverage computed twice, lines 59, 84, 88, 96
Rationale: The run already finds uncovered Releases for the footer. Store that result and have the recall eval read it, rather than keeping a second calculation.

11. Severity: Nit
Scope: status, lines 3 and 134
Rationale: The spec is marked "ready-for-agent," but line 134 says the project CLAUDE.md must be reconciled before /cycle starts. Either resolve that first or change the status.

Limits of this review:
- I did no code search. The git snapshot shows no source code in this repo, and Project 1 (triage_agent) was not supplied, so the reuse claims for the LLM client, test fakes and metrics are unverified.
- README.md and CLAUDE.md were not supplied, so I checked project fit against the ADRs and the glossary only.
- I did not check library APIs (LangGraph Send, fastmcp, Tavily).

---

## Reviewer 2: egm-inventive-catalyst (Mode: REVIEW)

I found 8 false compromises or contradictions in the Watch v1 spec: 5 Major and 3 Nit.

The review is complete. I read the persona, all 138 lines of the target and every supplied context file: the glossary and ADR-0001 through ADR-0011. Every file opened without error.

### Finding 1
1. **Severity:** Major
2. **Affected Scope:** Implementation Decisions > Budget (line 70), the Web port (line 74), user stories 26-27 (lines 42-43), and release coverage (lines 59, 96).
3. **False Compromise:**
   - Line 70 splits searches and page fetches evenly across the Seed branches "so parallel branches never coordinate". It treats "no coordination" and "budget goes where the work is" as if you can only have one.
   - With the defaults, that leaves 7 searches and 22 fetches for six Seeds. Each Seed gets about 1 search and 3 fetches, and the remainder doesn't divide evenly.
   - A Seed with no Releases this week gets the same share as a monorepo that published several. The quiet branch's share is wasted. The busy branch hits its cap and leaves Releases uncovered, which lowers the coverage number (line 59).
   - Line 135 itself flags the even split as "added while writing".
4. **Proposed Resolution:** Preliminary Action.
   - Plain code already fetches every Seed's Releases before the fan-out (line 76), so the workload per Seed is known in advance.
   - Work out each share from that: zero (or skip the branch) for a Seed with no Releases, and the rest weighted by Release count, with a minimum of 1 fetch for any Seed that has Releases.
   - Branches still never coordinate at run time. The allocation is a pure function that can be tested directly (line 115).
   - Also say whether the Releases API calls (line 74, "each counted against the budget") come out of the 30 page fetches. If they do, plain code spends 6 or more fetches before any branch starts.
5. **Secondary Liabilities:**
   - A Seed that publishes many trivial patch or nightly releases gets an outsized share. It needs a per-Seed cap or some other weighting.
   - The footer's "which budget was hit" becomes harder to read.
   - With budgets this small, rounding matters, so the rule for leftovers must be written down.
   - Pooling unused shares for a second pass would need a join point, which is real coordination.

### Finding 2
1. **Severity:** Major
2. **Affected Scope:** Budget (line 70), the LLM call sites (line 82), user story 26 (line 42), and ADR-0008.
3. **False Compromise:**
   - The token cap cannot be a hard cap and also let every drafted Claim be checked. Line 42 promises "a run never spends more than I allow". Line 70 says that once a branch hits its share, "its drafted Claims still go to the Critic". If the share that was hit is tokens, the Critic calls and any revisions spend past the cap.
   - It is unclear whether the token cap is split per branch. Line 70 says "the rest is split evenly" only after describing searches and fetches. A single run-wide counter would force the parallel branches to coordinate, which line 70 rules out.
   - The calls made after the branches merge (Highlights pick, summary, summary check, line 82) have no reserved share. So busy weeks, the ones most likely to hit the cap, are the ones most likely to lose their Highlights.
4. **Proposed Resolution:** Beforehand Cushioning. Reserve the checking cost up front, the same way Discovery already gets a fixed share. Two options:
   - (a) Separate token caps for gathering, checking and Highlights. The roles already have separate settings (line 46).
   - (b) A Critic call's input is bounded (one Claim plus one passage), so stop drafting once a branch's remaining tokens fall to (pending Claims × estimated check cost × (1 + revise rounds)).

   Either way the cap stays hard and every drafted Claim is still checked.
5. **Secondary Liabilities:**
   - Reserved tokens sit unused in quiet weeks.
   - The estimate relies on a token-count rule of thumb that may be off for the local model's tokenizer, so it needs a margin.
   - There are more budget fields to validate (line 18) and to explain.

### Finding 3
1. **Severity:** Major
2. **Affected Scope:** The Evidence guard (line 78; user story 16, line 32), the revise loop (line 80), and Highlights picking (lines 38, 82).
3. **False Compromise:**
   - The guard makes the model retype the passage. It rejects anything that is not an exact match after whitespace normalisation, and each rejection costs a revise round (lines 78, 80). This sets "catch invented quotes for free" against "don't lose true Claims to copying slips".
   - The default model is a 9B model with reasoning off (line 73). Release notes are full of backticks, markdown bullets, curly quotes and links, which small models routinely change or cut short with an ellipsis.
   - Two slips and a true, well-sourced Claim is dropped. Coverage falls, and the footer counts it as something "the Critic cut" (line 37), which blames the wrong step.
   - Line 135 invites a challenge to this guard.
4. **Proposed Resolution:** Inversion: the model points to the passage and code copies it.
   - Smallest version, snap-to-source: the guard finds the closest substring of the fetched text (stdlib `difflib`, no new dependency). Above a high similarity threshold, it replaces the Evidence with the exact page text. Below the threshold, it rejects as now.
   - Stronger version, Preliminary Action: split each fetched page into numbered passages when it is fetched. The Researcher cites passage IDs and code copies the text, so an invented quote cannot exist.
   - Apply the same idea to Highlights. Line 38 says they are "picked and quoted word for word". Instead, the LLM returns three Claim IDs and code copies the text.
   - In both versions the Critic still rules on the real page text.
5. **Secondary Liabilities:**
   - Snap-to-source: the threshold needs tuning, and fuzzy matching is slow on long pages unless it searches in windows. A snapped passage can be wider or narrower than the model meant, which may draw "partly supported".
   - Passage IDs: the numbering adds tokens to a small local context, and splitting markdown, lists and code blocks cleanly is fiddly. The model can cite the wrong ID, which the Critic then catches.
   - The guard test (line 107) has to be rewritten.

### Finding 4
1. **Severity:** Major
2. **Affected Scope:** The Claim fields (line 77), the guard (line 78), the Critic's input (line 79), coverage (lines 59, 96), and the Problem Statement (line 9).
3. **False Compromise:**
   - Isolating the Critic is implemented as "Claim text plus one passage only" (line 79). That cannot check the first failure the Problem Statement names: wrong version numbers (line 9).
   - A Release's version often lives only in its tag or title from the API (line 74), not in the body passage a Claim quotes. So a true "0.3.1 deprecates X" whose passage says only "deprecates X" either gets revised away, or a wrong version gets passed leniently.
   - If the passage comes from a different Release's notes, or from a CHANGELOG that lists several versions, it still matches word for word. The Critic sees nothing wrong, and the mislabelled Claim marks the wrong Release as covered (line 59).
   - Line 78 only describes matching against fetched pages. It never says what text the guard checks when Evidence comes from Release notes obtained through the API.
4. **Proposed Resolution:** Extraction: move the version and attribution check out of the LLM and into plain code, which already holds the trusted Release record.
   - For Seed Claims whose Source is the Release, check the passage against that specific Release's notes.
   - Check any version-like string in the Claim text against the Release tag.
   - The Critic keeps judging meaning only. Isolation holds, because line 33 guards against the Researcher's reasoning, and these facts come from the GitHub API through plain code.
5. **Secondary Liabilities:**
   - Version formats vary (`v0.3.1`, `0.3.1`, `langchain-core==0.3.1`), so the matcher needs tests (line 115).
   - Claims grounded in a linked PR or docs page need a rule for when the check applies.
   - The headline eval (line 95) measures the Critic alone. Once code checks run before the Critic, the false-accept rate users actually see comes from guard plus Critic. Most "wrong version" perturbations from ADR-0005 would be caught before reaching the Critic, so report both numbers or say which one the headline means.

### Finding 5
1. **Severity:** Major
2. **Affected Scope:** User stories 12 and 27 (lines 28, 43), the graph entry point (line 76), the footer (line 84), the store (line 86), coverage (lines 59, 96), and the Seed-failure test (line 111).
3. **False Compromise:** Keeping one Seed's failure from stopping the others is bought with silence.
   - The footer (line 84) and the store (line 86) have no place to record that a Seed failed.
   - If the Releases fetch itself fails, that Seed has no known Releases. That fetch is plain code that runs before the fan-out (line 76), and rate limits are a named cause (lines 28, 47).
   - The Seed's section is then empty, nothing is listed as uncovered, and the coverage check counts it as fully covered.
   - A failure looks exactly like a quiet week. That contradicts line 9's promise to "see what was dropped and why".
   - The test at line 111 only checks that the other Seeds still report.
4. **Proposed Resolution:** Blessing in Disguise: make the failure a recorded fact.
   - Store a status per Seed for each run: ok, budget hit, or failed with a reason.
   - Name failed Seeds in the footer.
   - Treat a Seed whose Releases could not be fetched as coverage "unknown", not "covered", in both the footer and the recall eval.
   - Have the line 111 test check that the footer names the failed Seed.
   - Optional: the recorder (line 92) could serve as a read-through cache on a re-run, so a re-run makes live calls only for the failed Seed.
5. **Secondary Liabilities:**
   - The footer gets more lines, and the store needs a per-Seed status column.
   - Coverage gains a third state that README numbers must explain.
   - With the cache option, successful Seeds return the same model output on a re-run, so a fresh run needs a flag. The record directory also grows, and caching breaks if requests contain changing fields such as timestamps or tool-call IDs.

### Finding 6
1. **Severity:** Nit
2. **Affected Scope:** The default model (line 73; user story 29, line 45), the shape of the per-branch loop (line 76), and ADR-0011.
3. **False Compromise:**
   - ADR-0011 rejects a Critic from a different model family because two models plus parallel contexts would not fit in 16 GB and would swap mid-run. That assumes "two models" means "two models loaded at the same time".
   - The swapping actually comes from line 76's per-branch Researcher → Critic loop, which switches between the two roles across seven parallel branches.
4. **Proposed Resolution:** Segmentation in time. Run the graph in phases: all branches draft, then all Claims are checked, then revisions, then checks again, then Highlights. Only one model is active in each phase, so a run has a small fixed number of swaps (under ten) instead of constant churn.
   - This is not needed now, because the eval measures self-agreement and ADR-0011 says to revisit if it shows a gap.
   - The seam tests ignore call order (line 104), so this reshape stays cheap if the eval calls for it.
5. **Secondary Liabilities:**
   - The points where phases wait for each other are a form of coordination, and the slowest branch holds up each phase.
   - A failed branch must not block the next phase.
   - Total run time may go up.

### Finding 7
1. **Severity:** Nit
2. **Affected Scope:** User story 6 (line 22), the store (line 86), and the re-run test (line 112).
3. **False Compromise:**
   - "Re-runs never duplicate" is achieved by deleting the old run's rows (line 86), which trades history for no duplicates.
   - Prompt tuning re-runs the same week over and over. Each re-run destroys the previous Claims, Verdicts and revision histories, which are the "real Researcher output" the eval set is built from (lines 53, 136).
   - A manual re-run that hits a rate limit replaces a complete Report with a worse one.
4. **Proposed Resolution:** Intermediary (a level of indirection). Keep every run, and have (Watch, window end date) point at the current one. Reports, MCP tools and search read only current runs.
5. **Secondary Liabilities:**
   - Storage grows, so keep only the last N runs per key.
   - Every read must filter on the current pointer. If `search_claims` forgets to, the duplicates line 22 exists to prevent come back.
   - The test at line 112 changes from "no duplicate rows" to "no duplicates visible to readers".

### Finding 8
1. **Severity:** Nit
2. **Affected Scope:** Highlights wording at lines 13, 38, 40, 82, 84 and 110, plus the Highlights entry in GLOSSARY.md.
3. **False Compromise:** This is a wording contradiction, not a trade-off.
   - Lines 13 and 38 and the glossary say "up to three" Claims.
   - Lines 40 and 84 say there are no Highlights with fewer than three supported Claims.
   - Line 82 checks the summary against "the three Highlighted Claims", and the test at line 110 expects three.
   - So in practice it is exactly three or none, and a builder reading "up to three" may ship one or two.
4. **Proposed Resolution:** No pattern is needed. Reword it to "three supported Claims, or none in a week with fewer" in the spec, ADR-0010 and the glossary.
5. **Secondary Liabilities:** None.

### Checked and not flagged
Each of these names its rejected alternative with a concrete reason:
- Runs start only from the CLI and the MCP server is read-only (ADR-0006).
- No corroboration across two Sources (ADR-0003).
- No human-approval gate (line 100).
- Project 1 code is copied, not shared as a package (ADR-0007).
- False-accept rate is the headline eval number (ADR-0004).

Not checked: there is no code to inspect, and I took ADR-0011's VRAM and model-size figures as given. Findings 2, 4 and 5 are contradictions a builder will run into in the first slice, so they are worth settling before /cycle starts.

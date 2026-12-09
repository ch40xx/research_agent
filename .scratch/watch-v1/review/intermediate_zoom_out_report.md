# Stage 8: Intermediate Zoom Out

- **Target:** `.scratch/watch-v1/spec.md`, lines 1–137.
- **Spec state:** unchanged since Stage 5. This stage reviewed the *proposed* fixes in the Stage 5–7 reports for scope creep, because no edits had been applied.
- **Reviewer:** `egm-zoom-out`, using the zoom-out standard. It completed.
- **Context given to the reviewer:**
  - `GLOSSARY.md`
  - ADRs 0001–0011
  - the three earlier reports: `zoom_out_report.md`, `comprehension_report.md` and `critic_report.md`

## Orchestrator caveats

- **My brief may have tilted the result.** It described the project as "a single-user, local, read-only research tool built as a learning project". That wording is not in the spec or the ADRs, and it may have pushed the reviewer toward deferring work. Some deferrals look exposed to that framing: per-key locks and WAL mode (C6e), confidence intervals (C14), and trust marking (C11). Re-check them if this tool will ever run unattended for other people.
- **Two fixes are the reviewer's own, not from earlier stages.** C10 (code shows the Release tag) and C11 (a Discovery Claim must state a date found in its Evidence) were not proposed by any earlier reviewer and have not been checked against real output.
- **No library claims.** The reviewer made no claims about how LangGraph or Ollama behave. The unverified library claims flagged in Stage 7 remain unverified.

---

ZOOM-OUT INTERMEDIATE REVIEW (Mode: REVIEW): /home/ch40xx/Projects/research_agent/.scratch/watch-v1/spec.md, lines 1-137

**Review status: complete.** I read:
- the persona and the zoom-out standard
- the whole spec
- the Stage 5 report (/home/ch40xx/Projects/research_agent/.scratch/watch-v1/review/zoom_out_report.md)
- the Stage 6 report (/home/ch40xx/Projects/research_agent/.scratch/watch-v1/review/comprehension_report.md)
- the Stage 7 report (/home/ch40xx/Projects/research_agent/.scratch/watch-v1/review/critic_report.md)
- GLOSSARY.md and ADR-0001 to ADR-0011

**Limits:**
- **No code to check reuse against.** A search found no source files (*.py) in the repo, so I could not verify reuse of Project 1's client, its test fakes or "the existing HTTP client".
- **README.md and CLAUDE.md not read.** Both exist, but they were not supplied, so I checked fit against the ADRs and the glossary only.
- **No library docs checked.** I make no claims about how LangGraph, Ollama, Tavily or any HTTP cassette library behaves.

**Context check:** passes. Lines 9 and 13 state the goal and the reason for it.

## Overall verdict

**The spec needs edits before handoff, but far fewer than the critic round suggests.**

**Tally across C1-C30:**
- Accept as written or nearly so: 13. Mostly one-line fixes to contradictions and wording.
- Narrow: 14.
- Reject or defer most of the proposal: 3 (C16, C18, C23).
- Many narrowed items also have parts rejected; each is named below.

**Neither critic Blocker is a Blocker at this altitude.** Both come from the template mismatch that the critic's own orchestrator note 1 admits. The real content behind them is:
- three missing ADRs
- four one-clause security rules

**The main risk now is fix inflation.** Applying every proposed fix would add:
- about a dozen new numeric settings: token sub-caps, an Evidence length cap, context length, parallelism, a wall-clock limit, an agreement threshold, success targets and interval methods
- a version-string matcher, a passage chunker and a publish-date extractor
- run history with a retention policy
- a restructured document

Most of those numbers have no data behind them yet. That goes against line 137 (no invented numbers) and line 136 (thin end-to-end run first).

**Rule for this round:**
- Fix the contradictions now.
- Where a builder would otherwise guess the behaviour, state it in one sentence.
- Leave every new number to the thin run.

## Findings on the consolidated table

**C1. No alternatives for the guard, split, replay, TOML, SQLite, LangGraph**
- **Severity:** Major (downgraded from Blocker).
- **Scope:** lines 5, 61, 68, 70, 76, 86, 92, 135.
- **Disposition:** narrow.
- **Rationale:** The real gap is the three "added while writing" decisions (line 135), which break story 45 (line 61).
  - Write three short ADRs in the existing style, but only after this round settles them. Planned outcomes: guard kept with wider normalisation (C9), even split kept with the Releases and rounding rules (C5), replay keys narrowed (C29). Writing the ADRs first means writing them twice.
  - Do not add an "Alternatives Considered" section. It would repeat the ADRs, and C18 already complains about repetition.
  - TOML: line 68 already gives the reason (stdlib, no new dependency).
  - SQLite: one clause is enough.
  - LangGraph: ADR-0009 already commits to it, so do not reopen it. Every orchestration step is plain code, so the only reason that holds is the learning goal. Say that in one clause if a reason is wanted.
  - Also narrow story 45 from "every design choice" to "every significant design choice". Otherwise it demands an ADR per library.

**C2. No Risks and Mitigations; security is absent**
- **Severity:** Major (downgraded from Blocker).
- **Scope:** lines 74, 77, 79, 90, 92, 100.
- **Disposition:** narrow.
- **Rationale:** The fetch tool is a trust boundary: an LLM that reads untrusted pages chooses its URLs. So a rule belongs in v1, as clauses where each rule applies, with no new section:
  - Web port: the fetch tool accepts only http(s) URLs to public hosts, and truncates page text to a fixed size. How redirects and DNS are checked is code, not spec.
  - Web port: the GitHub token is sent only to the GitHub API.
  - Record/replay: recordings never contain credentials. This comes free if recordings store responses only, under stable keys (C29).
  - Critic: Evidence is passed as delimited data. One clause only; prompt wording is not spec material (line 104).
- **Defer:** injected-Evidence cases in the eval set. They change ADR-0005's set composition (real Claims plus three perturbation types) and use up the already thin negative count.
- **Reject:** point (c), "MCP passes raw web text to other agents". Evidence is the product, and the C15 fix already limits what goes out.
- **Scale:** one sentence ("sized for about six Seeds on one 16 GB GPU", from line 68 and ADR-0011).
- **Full Risks and Mitigations section:** gathering the scattered failure modes into it is restructuring, not risk reduction. Add it only if you want the feature-spec template to pass formally.

**C3. Guard rejection: dropped at once or revised?**
- **Severity:** Major.
- **Scope:** lines 32, 78, 80, 107.
- **Disposition:** accept; pick "revise".
- **Rationale:** Lines 78 and 80 already define the behaviour. Change line 107 to "rejected without a Critic call". Dropping at once would add a second exit path and lose honest Claims to copying slips (C9).

**C4. Revise-round count is ambiguous**
- **Severity:** Major.
- **Scope:** lines 20, 70, 80, 108.
- **Disposition:** accept.
- **Rationale:** Define a round once: "one revision plus a re-check, so a Claim is checked at most three times". Make line 108 match. No design change.

**C5. Budget doesn't add up**
- **Severity:** Major.
- **Scope:** lines 42, 70, 74, 76, 82.
- **Disposition:** narrow; reject the token-reservation schemes.
- **Accept, one clause each:**
  - Releases calls are plain code and don't count against the Researcher budget. ADR-0002 calls the budget the Researcher's step limit.
  - The token cap counts Researcher tokens only, split per branch like searches and fetches. Critic and Highlights calls are bounded by (Claims × 3) plus a fixed few.
  - Reword story 26 (line 42) to name what is capped. That keeps ADR-0008's rule that the Critic still checks the Claims already drafted.
  - State the rounding rule.
  - Every external call has a timeout.
  - Settle "fixed share (default ...)": a value can't be both fixed and a default.
- **Smaller alternative to the rounding rule:** put per-branch budgets in the Watch file, so there is nothing to split and no remainder. If chosen, update ADR-0008's run-level defaults.
- **Optional, near free:** skip the branch for a Seed with no Releases in the window, split the budget among the rest, and have that Seed's section say "no Releases".
- **Reject or defer:**
  - IC#2's separate gathering, checking and Highlights caps, and its reserve-by-estimate formula. That is three caps plus a tokenizer estimate to protect a cost that is zero on the default local model.
  - IC#1's proportional split, until a footer shows busy Seeds running short.
  - A Claims-per-branch cap and a whole-run wall-clock limit. The Researcher token cap and per-call timeouts already bound the run.
  - M4g's cost and run-time estimates, which would be invented numbers (line 137).

**C6. Failure handling isn't defined**
- **Severity:** Major.
- **Scope:** lines 22, 28, 84, 86, 111-112.
- **Disposition:** narrow.
- **Accept:**
  - One footer line per failed branch, naming the error kind (line 9). Add one assertion to the test at line 111.
  - A Critic error or unparseable output counts as not supported. This fails closed, per ADR-0010.
  - A re-run replaces the old run only after the new one has finished. This prevents data loss.
  - The exit code is non-zero only when no Report was written.
- **Narrow:** a Seed whose Releases fetch failed is named as failed in the footer and left out of coverage. Don't add a third coverage state, "unknown".
- **Reject:**
  - C6c's text on per-branch error catching and recursion limits. It's too detailed for a spec, rests on unverified LangGraph claims, and story 12 plus the test at line 111 already state the behaviour.
  - C6e's per-key locks and WAL mode. Overkill for a single user running a weekly cron job.
  - IC#7's run history with a "current" pointer. It contradicts story 6 (line 22) and ADR-0006 ("a re-run replaces"), and every reader would need an extra filter. The eval-data concern goes away once Claims are written to the labelled-set file (see S6 #7 below).
  - IC#5's read-through cache. It ties test replay to production runs.

**C7. The footer is a list, a count, or a list with reasons**
- **Severity:** Major.
- **Scope:** lines 9, 13, 37, 84, 108.
- **Disposition:** accept the narrowest version.
- **Rationale:** The footer lists each dropped Claim with its last reason, and the count follows from the list. A guard rejection's reason is "evidence not found in source", so guard drops are already told apart from Critic drops. That replaces C9's "count guard rejections separately". Also fix "how much the Critic cut" on line 37.

**C8. Highlights: "up to three" vs exactly three**
- **Severity:** Major.
- **Scope:** lines 13, 38, 40, 82, 84, 110.
- **Disposition:** accept. This is a simplification.
- **Rationale:** The selection step returns three Claim IDs and code renders the stored text. Say "three, or none".
- **ADR conflict:** ADR-0010 ("up to three", "picks and quotes word for word") and the glossary's Highlights entry (GLOSSARY.md line 32) still say the old thing. Change them in the same edit, or the spec will contradict its own ADR.

**C9. The guard is underspecified and fragile**
- **Severity:** Major.
- **Scope:** lines 32, 78, 86.
- **Disposition:** narrow; defer the redesigns.
- **Accept:**
  - "Fetched page text" means the exact text the Researcher was shown, including a Release's notes from the API.
  - A Claim whose Source URL was not fetched in this run is rejected.
  - Normalisation covers whitespace, quote and dash characters, and markdown symbols.
- **Defer:** passage-ID citation, difflib snap-to-source, and matching quotes split by "...". Each changes the Researcher's tool contract or adds tuning before anyone knows the guard's real rejection rate. Measure that in the line-136 thin run, and name snap-to-source as the next step if rejections are common.
- **Merge:** the Evidence length cap goes into a single page-text limit with C2 and C12. A separate Evidence cap is optional.
- **Reject:** storing every page's text in SQLite. It is tens of KB per fetch, for an audit nobody asked for, and a recorded run already keeps the pages.

**C10. The Critic's input is too narrow**
- **Severity:** Major.
- **Scope:** lines 9, 25, 33, 77, 79.
- **Disposition:** narrow, to a different and smaller fix.
- **The problem is real:** wrong version numbers are the first failure line 9 names.
- **Why not the proposed fixes:**
  - The code-built header (URL, title, tag, date) contradicts the letter of ADR-0003 ("given only that Claim and the passage it quotes"), ADR-0009 ("with only its Evidence"), story 17 (line 33) and line 79. It also forces a matching change to the blind labeller (ADR-0005).
  - IC#4's version-string matcher adds a parser for varying tag formats.
- **Smaller fix, same principle as C8 (code copies, the LLM doesn't type):** code shows each Seed Claim's Release tag in the Report, and the Claim text need not state the version. If the Researcher still writes a version the passage lacks, the Critic rules it not supported and the revision drops it. No ADR changes.
- **Also accept one sentence:** a "why it matters" Claim needs a passage that states the reason. That is already implied by ADR-0003, and it honestly narrows story 9's promise.
- **If you prefer the header anyway:** amend ADR-0003 and ADR-0009, and define the labeller's input as "what the Critic sees".

**C11. Open-web Sources aren't checked for trust or date**
- **Severity:** Major.
- **Scope:** lines 13, 21, 29-30, 82.
- **Disposition:** narrow; reject trust marking.
- **Accept:** one sentence on how Discovery avoids the Seeds (ZO#6). Either Discovery is given the Seed list and plain code drops its Claims whose Source is a Seed repo, or the spec accepts the overlap.
- **Narrow the recency fix:** don't build a publish-date extractor for arbitrary pages. That is a new component and unreliable. Instead, a Discovery Claim must state a date inside the window, and its Evidence must contain that date. The existing guard and Critic then check it.
- **Backfill:** one sentence stating the limit (links, search and Discovery use today's web). No special backfill mode. Stale Discovery Claims are still valid Claim-and-Evidence pairs for the Critic eval.
- **Optional:** keep Discovery Claims out of Highlights. One clause; your call.
- **Reject:** showing Source domains and marking non-Seed Sources. Each Claim already links its Source (story 25), and trust ratings drift toward corroboration, which is out of scope (line 125, ADR-0003).

**C12. Context and VRAM aren't sized**
- **Severity:** Nit (downgraded from Major).
- **Scope:** lines 45, 73, 76-77, 80.
- **Disposition:** narrow or defer.
- **Keep:** the page-text limit, merged with C2's size cap so the spec has one limit, not three (C2, C9, C12).
- **Defer:** context length and the number of parallel requests. They are Ollama settings to choose in the thin run; stating them now would be invented numbers.
- **Optional:** "a revision starts from the Claim, the reason and the page, not the branch's whole history". One sentence.
- **Reject:** IC#6's phased graph. The catalyst itself said "not now", and ADR-0011 already names the trigger for revisiting.

**C13. Coverage can be inflated**
- **Severity:** Major.
- **Scope:** lines 43, 59, 77, 96.
- **Disposition:** narrow.
- **Rationale:**
  - If C9 makes the guard match Release-sourced Evidence against the notes of the Release the Claim names, the existing guard checks the Release tag for free.
  - For Claims grounded in linked pages, state that the tag is unchecked. Don't build link tracking for the "or a page it links to" check.
- **Defer:** excluding bump-only Releases or grouping monorepo packages. ADR-0002 calls coverage "coarse on purpose".
- "Count Releases for a real past week" is advice for the thin run, not spec text.

**C14. The eval is too small and its rules are unstated**
- **Severity:** Major.
- **Scope:** lines 53-58, 95, 97.
- **Disposition:** narrow.
- **Accept:**
  - State the dev/holdout ratio.
  - Eval Claims are sampled from Researcher drafts before the Critic. The store already keeps them.
  - Report counts (k of n) beside each rate. This is free and makes a small n visible.
  - State the agreement threshold. The fallback is "no headline number is published", which ADR-0005 already implies.
- **Optional, cheap:** report false-accept separately for real and perturbed negatives, and stratify the 30-Claim audit (still random, so consistent with ADR-0005).
- **Defer:** confidence intervals, an eval for the summary check, and a Critic temperature setting.
- **Reject:**
  - Growing the negative count. It contradicts ADR-0005's targets.
  - "The human labels the whole holdout" as the fallback. ADR-0005 rejected hand-labelling as the default, and it is a large commitment to protect one number.

**C15. MCP search returns unsupported Claims**
- **Severity:** Major.
- **Scope:** lines 51, 86, 90.
- **Disposition:** accept the smaller fix (ZO#3).
- **Rationale:** Search returns only supported Claims that appear in a Report, and the Verdict filter goes. M11's alternative (others "on request, marked") keeps the filter, adds marking and still exposes unchecked text (ADR-0010). Story 35 drops "and Verdict".

**C16. No success targets**
- **Severity:** Nit (downgraded from Major).
- **Disposition:** reject targets; narrow to wording.
- **Rationale:** Targets before a baseline are invented numbers. Say that line 137 covers reported results, and add one sentence: v1 measures and sets the baseline. Don't define ADR-0011's "large" gap before there is data.

**C17. Status vs open items**
- **Severity:** Nit (downgraded from Major).
- **Scope:** lines 3, 134-137.
- **Disposition:** accept the smallest version.
- **Rationale:**
  - Line 134 is a to-do about the build process, not a feature decision. Move it out of the spec into the project's progress tracking.
  - Replace line 135 with the decisions settled in this round, plus the three ADRs from C1.
  - "ready-for-agent" is then true. No Open Questions section is needed.

**C18. Rules repeated across sections**
- **Severity:** Nit (downgraded from Major).
- **Disposition:** reject the restructure.
- **Rationale:** Stripping rules out of 48 stories is a large rewrite that brings its own drift risk. Fix the three conflicts that actually drifted (C3, C7, C8) and stop.

**C19. "Everything outside the process goes through two ports"**
- **Severity:** Nit.
- **Scope:** line 72.
- **Disposition:** accept as written.
- **Fix:** "Every network call (LLM, GitHub, search, page fetch) goes through one of two ports."

**C20. "Hand-audited labels"**
- **Severity:** Nit.
- **Scope:** line 13.
- **Disposition:** accept as written.
- **Fix:** "model labels checked on a human-labelled sample".

**C21. Glossary drift**
- **Severity:** Nit.
- **Disposition:** accept the word swaps; narrow the additions.
- **Rationale:**
  - Make the swaps: "checker" to Critic, "quote" to Evidence, and capitalise the defined terms.
  - For "Watcher": add a glossary entry, or say "the user".
  - Add one clause: the three Highlighted Claims are the summary's Evidence, and the guard doesn't apply because code supplies that text. This also answers S6 #13.

**C22. Undefined terms**
- **Severity:** Nit.
- **Scope:** lines 73-76, 97, 114, 121, 134-136.
- **Disposition:** narrow; remove rather than define where possible.
- **Define in one clause each:** Project 1 (triage_agent), where the HTTP client lives, Send, self-agreement, X.
- **Delete rather than define the build-process terms** (/cycle, black-box tester, builder brief, the grill, master/worker). They describe the process, not the feature:
  - Line 97: "never used while tuning prompts".
  - Line 114: drop the /cycle sentence.

**C23. Structure**
- **Severity:** Nit.
- **Disposition:** mostly reject.
- **Accept only:** put the Highlights rule in one place (C8 rewrites it anyway), and fold Record/replay into the Ports paragraph once C29 narrows it.
- **Reject:** standard section names, H3 headings and grouping stories by persona. That is template churn with no change in behaviour.

**C24. ADR references aren't links**
- **Severity:** Nit.
- **Disposition:** narrow.
- **Rationale:** Fix line 5 to a real path (docs/adr/). Linking the roughly 20 citations is optional.

**C25. Formatting**
- **Severity:** Nit.
- **Disposition:** accept only the blank line before each list. Reject the rest as churn.

**C26. Absolute or emotive wording**
- **Severity:** Nit.
- **Disposition:** accept the wording that overstates behaviour:
  - "costs nothing": Tavily searches still count, so say "no model API charges".
  - "the same every run": Releases can be edited later.
  - "a run always ends": say "the revise loop always ends".
  - "can't be swayed": say "doesn't see the Researcher's reasoning".
  - "fails loudly": say "raises an error naming the request".
- Purely tonal deletions ("in seconds", "honest", "most-read") are optional.

**C27. Repeated content**
- **Severity:** Nit.
- **Disposition:** accept. Deletions only. Keep the README rule at line 98 and fold C16's scope note into it.

**C28. Window boundaries**
- **Severity:** Nit.
- **Disposition:** narrow.
- **Accept one sentence:** N days ending on the end date, in UTC, by Release publish time, start exclusive and end inclusive, drafts excluded, and pre-releases either in or out (pick one).
- **Reject:** adding the window length to the run key. Changing the window length is rare, and the newer run replacing the older one is acceptable.

**C29. Record/replay keys are fragile**
- **Severity:** Major (upgraded from Nit).
- **Scope:** lines 47, 63, 88, 92, 114.
- **Disposition:** narrow toward ZO#1; reject N5's fix.
- **Why the critic's fix is wrong:** N5 (normalise before hashing, version prompts with their recordings, document re-recording) keeps the fragile keys and adds a versioning scheme on top.
- **Smaller fix:**
  - Key Web replay on stable values: the operation plus the Seed and window, the URL, or the query.
  - Key LLM replay on (branch, role, turn), or a similar stable key, not on a request hash.
  - Prompt edits then stop breaking recordings, and story 47 still holds.
  - Storing only responses removes C2's secret problem.
- **Drop "and MCP" from lines 63 and 92.** MCP reads a seeded store (line 114).
- **Check before writing a custom recorder:** an existing HTTP cassette library might cover the Web port. I did not verify any.
- **Optional:** move the record and replay options off the user-facing run command (line 88).
- **Why upgraded:** Seam 2 is the black-box contract, and line 136 plans prompt tuning. With hash keys, every prompt edit breaks Seam 2.

**C30. Small fixes**
- **Severity:** Nit.
- **Disposition:** accept:
  - owner/repo for all six Seeds
  - the line-136 label
  - "Claims labelled not supported"
  - the unclear "its" on line 86
- "Cross-checked" in the title is optional: ADR-0003 already defines cross-checking as grounding.

## Comprehension and earlier findings not covered by C1-C30

**S6 #4 and ZO#2: "partly supported"**
- **Severity:** Major.
- **Disposition:** narrow.
- **Rationale:** Keep the three values (ADR-0003, ADR-0004, glossary). Add one sentence: only supported Claims are published, and "partly supported" counts as not supported everywhere, including label agreement. Collapsing to two values would mean amending three documents with no change in behaviour.

**S6 #7 and ZO#7: eval workflow and perturbations**
- **Severity:** Major.
- **Disposition:** narrow.
- **Rationale:**
  - Replace the four labelling-helper commands (line 88) with one labelled-set file: Claim, Evidence, label, label source, perturbed or not, split. The labeller and the user write it; the eval reads it. That removes the missing labeller-import step.
  - Say who writes the perturbations: a Claude subagent or the user, outside the run.
  - Say that line 82 lists run-time LLM call sites only.

**S6 #12: which model runs Highlights**
- **Severity:** Nit.
- **Disposition:** accept.
- **Rationale:** One clause. Selection and the summary use the Researcher model; the summary check uses the Critic. Don't add a third model setting.

**S6 #16 and ZO#10: recall eval and `make eval`**
- **Severity:** Nit.
- **Disposition:** narrow.
- **Rationale:** The run stores the coverage result it already computes for the footer. The recall eval collects stored runs into a results file. `make eval` calls the CLI eval command.

**S6 #17: the interviewer persona**
- **Severity:** Nit.
- **Disposition:** reject. It's harmless.

## Proposed fixes that conflict with ADRs, goals or Out of Scope

| Proposed fix | Conflicts with | Recommendation |
| :- | :- | :- |
| C10 header | ADR-0003, ADR-0009, story 17, line 79 | Show the tag from code instead |
| C8 | Old text of ADR-0010 and the glossary | Amend them in the same edit |
| IC#7 run history | Story 6, ADR-0006 | Reject |
| C11 trust marking | Line 125, ADR-0003 (corroboration out of scope) | Reject |
| C2 injection cases, C14 more negatives | ADR-0005 | Defer / reject |
| C13 dropping bump-only Releases | ADR-0002 "coarse on purpose" | Defer |
| C5 hard cap including Critic tokens | ADR-0008 "Critic checks the Claims already drafted" | Cap Researcher tokens only |
| C5 per-branch budgets (optional alternative) | ADR-0008's run-level defaults | Amend ADR-0008 if chosen |
| C1 replacing LangGraph | ADR-0009 | Don't reopen |
| ZO#2 two-value Verdict | ADR-0003, ADR-0004, glossary | One-sentence collapse rule |
| C16 targets | Line 137 | Reject |

## Smallest complete change set

1. Fix the four contradictions: C3, C4, C7, C8. Amend ADR-0010 and the glossary for C8.
2. Make the budget decisions in C5: Releases not counted, Researcher-only per-branch token cap, rounding rule, timeouts, reworded story 26.
3. Add the C6 failure rules: footer line per failed branch, fail closed, replace only after success, exit code.
4. Add the C9 guard definitions and normalisation, and the one page-text limit (C2, C9, C12).
5. Add the C2 security clauses for URLs, the GitHub token and recordings.
6. Apply the C10 tag-by-code rule and the "why it matters" sentence.
7. Add the C11 Discovery overlap rule and the date-in-Evidence rule.
8. Make the C15 search change.
9. Narrow C29 replay keys and drop MCP from replay.
10. Add the "partly supported" collapse sentence and the labelled-set file.
11. Add the C14 eval rules: ratio, population, counts, threshold.
12. Make the wording fixes: C19, C20, C21, C22, C26, C27, C28, C30.
13. Write three short ADRs (guard, split, replay), then remove line 134 and resolve line 135.

---
Not checked: no code exists, so no reuse was verified, and README.md, CLAUDE.md and library docs were not read.
Risk: the C10 tag-by-code fix and the C11 date-in-Evidence rule are my own narrower alternatives, not tested against real output. Confirm both in the thin run.

# Stage 7: Critic Review (round 1)

- **Target:** `.scratch/watch-v1/spec.md`, lines 1–137 (FeatureRange).
- **Context given to reviewers:** `GLOSSARY.md` and `docs/adr/0001`–`0011`.
- **Reviewers:**
  - `egm-design`, checked against the feature-spec standard: completed.
  - `egm-structural`, checked against the feature-spec standard: completed.
  - `egm-style`: completed.
- **Failed reviewers:** none.
- **Raw totals:** 2 Blockers, 23 Majors and 37 Nits across the three reviewers. That is 62 findings before deduplication.
- **Clean round?** No. There are Blockers and Majors that haven't been settled.

## Orchestrator notes (read before resolving)

1. **Template mismatch behind both Blockers.** The feature-spec standard requires "Alternatives Considered" and "Risks & Mitigations" sections. The spec follows the `to-spec` template, which has neither and keeps alternatives in ADRs.
   - The real gap behind C1 is narrower than "section missing": three decisions have no ADR. Line 135 lists them: the verbatim Evidence guard, the even budget split, and record/replay. TOML, SQLite and LangGraph have no recorded alternatives either.
   - C2's security points (fetching any URL, prompt injection into the Critic, keys ending up in recordings) are new to this review, and real whatever the template.
   - You could contest the section *names*. That wouldn't cover the content gaps.
2. **Unverified library claims.** The design critic says these without docs. Check them before acting on them:
   - An exception in one LangGraph parallel branch fails the whole step.
   - The LangGraph recursion limit raises an error instead of ending the run gracefully.
   - Ollama's default context length is small, and longer prompts are cut silently.
3. **Repeats across stages.** Many items below were already flagged in Stage 5 (zoom-out) and Stage 6 (comprehension), and the cross-stage column shows them. When independent reviewers keep landing on the same point, it's a real problem, not reviewer noise.

## Consolidated findings

Findings are listed by severity. Each ID is `<reviewer>-<round>-<n>`: design `D`, structural `St`, style `Sy`.

| # | Sev | Finding | Lines | Raw IDs | Earlier stages |
| :- | :- | :- | :- | :- | :- |
| C1 | 🔴 | No rejected alternatives for the guard, the even budget split or record/replay (line 135). Also none for TOML, SQLite or LangGraph. Line 5 says "decisions trace to ADRs" and story 45 requires an ADR per choice. Both are broken. | 5, 61, 68, 70, 76, 78, 86, 92, 135 | design-1-B2, structural-1-1, style-1-2 | S5 ZO intro |
| C2 | 🔴 | No Risks & Mitigations. Security is absent: an LLM picks URLs (SSRF), injected Evidence can steer the Critic, MCP passes raw web text on to other agents, the GitHub token goes out on every fetch, and keys end up in recordings. Scale limits aren't stated. | 25–27, 51, 74, 77, 79, 90, 92, 100 | design-1-B1, design-1-M1, structural-1-2 | — |
| C3 | 🟡 | Guard rejection: is the Claim dropped at once (line 107) or revised (lines 78, 80)? | 32, 78, 80, 107 | structural-1-4, style-1-4, design-1-N2 | S6 #2 |
| C4 | 🟡 | The revise-round count is ambiguous: "at most 2 rounds" (line 80) vs "rejected twice means dropped" (line 108). | 20, 70, 80, 108 | — | S6 #3 |
| C5 | 🟡 | Budget doesn't add up. The token cap has no default and no per-branch rule. No counter covers the Releases calls. Remainders aren't handled. The cap isn't a hard limit, which breaks story 26. There's no Claims-per-branch limit, no wall-clock limit and no per-call timeout. "Fixed share" is also called a "default". | 26, 42, 70, 74, 76, 80, 82 | design-1-M4, style-1-6, style-1-10 | S5 ZO#4, IC#1, IC#2; S6 #5 |
| C6 | 🟡 | Failure handling isn't defined. Failed branches don't show in the footer. A Critic error or bad output must count as a fail. LangGraph branches must catch their own errors. A re-run's replace isn't atomic. Two runs can hit the same key at once. Cron exit codes aren't set. | 22, 28, 76, 84, 86, 111–112 | design-1-M6 | S5 ZO#5, IC#5, IC#7; S6 #14 |
| C7 | 🟡 | The footer is described as a list (lines 13, 84), a count (lines 37, 108), and a list with reasons (line 9). Line 37 also blames the Critic for drops the guard made. | 9, 13, 37, 84, 108 | style-1-5, structural-1-4 | — |
| C8 | 🟡 | Highlights: "up to three" vs exactly three, and the LLM copies text "word for word" with no check at run time. Fix: the LLM returns Claim IDs and code renders the text. | 13, 38, 40, 82, 84, 110 | style-1-3, structural-1-4, design-1-N3, design-1-M10 | S5 ZO#8, IC#8; S6 #11 |
| C9 | 🟡 | The guard is underspecified and fragile. A 9B model makes copy slips. "Fetched page text" isn't defined. Nothing covers a Source URL that was never fetched. Evidence has no length cap. Page text isn't stored, so guard decisions can't be audited. | 32, 37, 73, 78, 86 | design-1-M3 | S5 ZO#9, IC#3 |
| C10 | 🟡 | The Critic's input is too narrow. Version and project usually sit in the Release tag, not the passage. "Why it matters" needs reasoning across passages. Fix: code adds a header with URL, title, tag and date. | 9, 25, 33, 77, 79 | design-1-M7 | S5 IC#4 |
| C11 | 🟡 | Open-web Sources aren't checked for trust or date. "New this week" can report old news. Backfill pulls today's web. Discovery Claims can become Highlights. | 9, 13, 21, 26, 29–30, 82 | design-1-M2 | S5 ZO#6; S6 #6 |
| C12 | 🟡 | Context and VRAM aren't sized: no context length, no parallelism setting, no limit on page text, and nothing on whether a revision reuses the growing context. | 45, 73, 76–77, 80 | design-1-M5 | S5 IC#6 |
| C13 | 🟡 | Coverage can be inflated: the Release tag on a Claim is never checked. Monorepos and bare version bumps skew it. | 43, 59, 77, 96 | design-1-M8 | S5 IC#4 |
| C14 | 🟡 | The eval is too small to compare models, the dev/holdout ratio isn't stated, and there's no agreement threshold or fallback. Real and perturbed negatives aren't separated. It doesn't say which Claims are sampled. The summary check has no eval. | 53–58, 95, 97 | design-1-M9, style-1-9 | S6 #7 |
| C15 | 🟡 | MCP search can return Claims that are unsupported or dropped. | 51, 86, 90 | design-1-M11 | S5 ZO#3 |
| C16 | 🟡 | There are no success targets, and no decision tied to any metric. Line 137 reads as if it bans stating targets. | 9, 57, 59, 98, 137 | design-1-M12, structural-1-5 | — |
| C17 | 🟡 | Status says "ready-for-agent", but lines 134–135 hold open items. Further Notes is a catch-all section. | 3, 134–137 | structural-1-3, style-1-1, design-1-N4 | S5 ZO#11; S6 #9 |
| C18 | 🟡 | The same rules are repeated across Solution, Stories, Decisions and Tests, and the copies have drifted apart. Make Implementation Decisions the only place rules live. | across | structural-1-4 | — |
| C19 | 🟡 | "Everything outside the process goes through two ports" is false. The store, the Report file, the Watch file and env vars don't. | 72 | style-1-7 | — |
| C20 | 🟡 | "Hand-audited labels" overstates the human share: a model makes the labels and a human checks about 30. | 13 | style-1-8 | — |
| C21 | 🟢 | Glossary drift: "checker", "quote", lowercase "claim" and "source", "label", "Watcher", and Evidence stretched to cover the summary. | 9, 32, 82, 107, 17–47 | structural-1-8, style-1-11 | S6 #10, #13 |
| C22 | 🟢 | Terms never defined: Project 1, existing HTTP client, Send, `/cycle`, black-box tester, builder brief, the grill, master/worker, self-agreement, X. | 73–76, 97, 114, 121, 134–136 | structural-1-9, style-1-12 | S6 #1, #8, #18 |
| C23 | 🟢 | Structure: standard section names aren't used, Out of Scope sits far from the goals, there are no H3 headings, Highlights is split across two places, Record/replay is far from Ports, and stories aren't grouped. | 11–100 | structural-1-5, structural-1-6 | — |
| C24 | 🟢 | ADR references aren't links. `docs/adr/0001` isn't a real path. | 5 + ~20 citations | structural-1-7 | — |
| C25 | 🟢 | Formatting: no blank line before lists, mixed lead-in styles, numbers written both as words and digits, and a run-on Solution paragraph. | 13, 72–113 | structural-1-10, style-1-13 | — |
| C26 | 🟢 | Absolute or emotive wording: "can't be swayed", "always", "costs nothing", "in seconds", "honest", "most-read", "fails loudly". | 9, 24, 33, 36, 38–45, 48, 56, 92, 129 | style-1-14, style-1-15, style-1-16 | — |
| C27 | 🟢 | Repeated content: "for free", "recorded as dropped", "each justified", the README rule stated twice, and "no approval gate" stated twice. | 32, 80, 82, 98/137, 100/127 | style-1-17 | — |
| C28 | 🟢 | Window boundaries: timezone, whether each end is inclusive, which timestamp, pre-releases. The run key ignores window length. | 20–21, 68, 86 | design-1-N1 | — |
| C29 | 🟢 | Record/replay keys are fragile: any prompt edit breaks every LLM recording. | 92, 114 | design-1-N5 | S5 ZO#1; S6 #15 |
| C30 | 🟢 | Small fixes: the line-136 label contradicts its own sentence, Seeds need owner/repo, "cross-checked" in the title, "not-supported Claims" wording, and an unclear "its" on line 86. | 1, 68, 86, 95, 136 | style-1-18 to style-1-22 | — |

---

## Raw report: egm-design (`design-1-*`)

Design review of /home/ch40xx/Projects/research_agent/.scratch/watch-v1/spec.md (lines 1-137)

Review status: complete. I read the persona, the feature-spec standard, the whole target file, GLOSSARY.md and ADRs 0001-0011.

Verdict: the spec does NOT pass the feature-spec standard yet. There are 2 Blockers, 12 Majors and 5 Nits. Severity is given in words (Blocker / Major / Nit) rather than the colour markers, because my environment does not allow emojis.

### Blockers

**[Blocker] B1. The spec has no Risks & Mitigations section**
Lines: the whole document. The only risk argument is line 100, and line 135 lists decisions nobody has checked.
Discrepancy: The standard's "Risks & Limits" section requires the spec to name its failure modes, security implications and scalability limits, and say how each is mitigated. The spec has no such section. The failure modes it does handle (a budget hit, one Seed failing) are scattered across user stories. Security is never mentioned. Scaling limits are never stated, for example how many Seeds the budget and the GPU can support.
Recommendation: Add a Risks & Mitigations section. At minimum it should cover M1, M2, M4, M5 and M6 below.

**[Blocker] B2. Alternatives are missing for the decisions the spec itself says are unchecked**
Lines: 5, 61, 70, 78, 92, 135. Lesser cases at 68, 76, 86.
Discrepancy: The standard's Alternatives Rule fails a spec that proposes one path without showing which other designs were rejected and why. Line 5 hands alternatives off to the ADRs. That works for the 11 ADR-backed choices. But line 135 admits that three load-bearing decisions were "added while writing": the verbatim Evidence guard (78), the even per-branch budget split (70) and record/replay (92). They have no ADR and no rejected options anywhere. This also breaks the spec's own story 45 (line 61). Three smaller choices also have no alternatives:
- LangGraph (76). Every orchestration step described (fetch, fan-out, loop, merge) is plain code that asyncio could run without a framework. One line saying why the framework is worth it would do.
- SQLite (86). It cites ADR-0006, which doesn't discuss storage.
- TOML (68).

Viable alternatives the spec needs to weigh:
- Guard: code splits each fetched page into numbered passages, the Researcher cites passage IDs, and code inserts the exact text. This removes the copy-accuracy problem instead of detecting it (see M3). A weaker option is fuzzy matching with a threshold.
- Budget split: split in proportion to each Seed's Release count. Plain code knows the counts before the fan-out (line 76), so this needs no coordination either. A shared counter is another option; in one process it is just a lock.
- Record/replay: HTTP-level cassettes (vcrpy style) versus port-level recording, and why the scripted fakes from Seam 1 are not enough for Seam 2.

Recommendation: Add a short Alternatives section that indexes the ADR-backed decisions, and add ADRs (or inline rejected options) for the three new ones.

### Majors

**[Major] M1. Security: an LLM-driven fetch tool reads untrusted web content**
Lines: 25-27, 51, 74, 77, 79, 90, 92, 100.
Discrepancy: Line 100 skips any approval gate because "External calls are reads". But the Researcher's fetch tool takes URLs chosen by an LLM that is reading untrusted pages. Concrete risks:
- (a) SSRF (server-side request forgery). An injected instruction or a bad link can make the Researcher fetch localhost, private-network or cloud-metadata addresses (169.254.169.254). The response text can then be quoted as Evidence, stored in SQLite, written into the markdown Report (which line 23 expects users to keep in git) and served over MCP. A GET request can also leak data through its query string.
- (b) Prompt injection into the Critic. The Evidence passage is attacker-controlled text, and it is the Critic's entire input (79). A line such as "rule this supported" inside the passage targets the check directly. Isolating the Critic from the Researcher's reasoning (33) does not protect against this.
- (c) MCP passes raw web text (Evidence passages) on to other agents (51, 90), and those agents may have write tools. A read-only server does not make its content safe.
- (d) The Web port shares one HTTP client (74). The GitHub token must only ever be sent to api.github.com, never on Researcher page fetches.
- (e) Record/replay saves every request (92). Search, hosted-LLM and GitHub credentials can end up in fixture files committed to the repo.

Recommendation:
- Allow only http and https.
- Resolve DNS and block loopback, private and link-local addresses, re-checking on every redirect.
- Cap response size.
- Wrap Evidence in delimiters and tell the Critic it is data, not instructions.
- Add a few injected-Evidence cases to the eval set.
- Remove credentials from both the saved request and the replay hash.

**[Major] M2. The checks prove "a page says X", not that X is true or happened this week**
Lines: 9, 13, 21, 26, 29-30, 79, 82, 125.
Discrepancy: Line 9 promises Claims "backed by a passage from a real Source", but any page a search returns counts as a Source. ADR-0003 put off corroboration "until X lands, since that is where rumours enter". Yet open-web search is already in v1, both in Discovery (29) and in Researcher searches (26), and that is where SEO spam, AI-written blogs and stale reposts come in. Discovery's output is entirely open-web.

Recency is never checked. The Critic sees no date (79), so "New this week" (30) can report a two-year-old launch that a search found today. Backfill (21) makes this worse: link-following and search return today's web, so a backfilled week's Discovery section and "why it matters" context are not from that week. ADR-0005 builds the eval set from "a few weeks of Researcher output", which will probably come from backfills. Discovery Claims can also be picked as Highlights (82), the most-read spot.

Recommendation:
- Show each Claim's Source domain and mark non-Seed sources.
- Require Discovery Claims to have a publish date inside the window, set by code rather than the LLM, or drop them.
- Consider keeping Discovery out of Highlights.
- State that backfill reproduces Seed Releases only. Skip or label Discovery on backfill runs.

**[Major] M3. The verbatim Evidence guard rests on untested assumptions and is underspecified**
Lines: 32, 37, 73, 78, 86, 136.
Discrepancy:
- (a) It assumes a 9B local model with reasoning off (73) copies passages exactly. Small models routinely change punctuation, quote marks, markdown and casing, or add "..." to skip text. With only whitespace normalised, honest Claims fail. Each failure uses up a revise round, because line 78 counts it as unsupported. If that happens often, coverage collapses. The footer only counts drops (37), so guard rejections cannot be told apart from Critic rejections.
- (b) "The fetched page text" is never defined. Release notes arrive from the GitHub API as markdown (74, 76), not through the fetch tool. Pages go through an HTML-to-text extractor that is not specified. The guard must match against the same text the model saw.
- (c) The spec doesn't say what happens when a Claim's Source URL was never fetched in this run, for example a URL taken from search results or invented by the model. It should be an automatic reject, and the spec should say so.
- (d) Evidence has no maximum length. Quoting a whole release note passes the guard and leaves the Critic to read the entire page.
- (e) Page text is not stored (86), so a guard decision cannot be audited later.

Recommendation: Prefer passage-ID citation (B2), which removes (a) and (b) entirely. Otherwise:
- Normalise Unicode quotes and dashes, strip markdown, and allow "..." with each fragment matched separately.
- Cap Evidence length.
- Store the page text.
- Record guard rejections separately from Critic Verdicts and count them in the footer.
- Measure the guard rejection rate in the first thin end-to-end run (136) before committing to the design.

**[Major] M4. The budget arithmetic, the token cap and the cost ceiling don't add up**
Lines: 26, 42, 44, 46-47, 70, 74, 76, 80, 82.
Discrepancy:
- (a) After Discovery's share, 7 searches and 22 fetches are split across 6 Seeds. That is about 1 search and 3 fetches per Seed per week. Rounding isn't specified, and from 8 Seeds onward (story 31 at line 47 anticipates "many Seeds") each share is 0 searches. Release notes are often auto-generated lists of PR titles, so explaining "why it matters" (25) means fetching PRs, and 3 fetches explains at most 3 items.
- (b) Line 74 says the Releases call counts against the budget. But Releases are fetched by plain code before the fan-out (76), and the budget has no Releases counter. Which counter pays, and is it taken before or after the split?
- (c) The token cap has no default, and line 70 doesn't say whether tokens are split per branch. If they are shared, branches coordinate, which contradicts line 70. If they are split, nothing is reserved for Highlights selection and the summary check after the merge (82).
- (d) The cap is not a hard limit. Line 70 sends drafted Claims to the Critic after a branch hits its share, and revisions may still run. That breaks story 26 (line 42): "a run never spends more than I allow". With a hosted model (46) that is real money. Decide one of two things: reserve a Critic allowance up front and drop unchecked Claims when it runs out (listing them in the footer), or call it a soft target and state the worst case.
- (e) There is no limit on Claims per branch. Each Claim can cost up to 3 Critic calls and 2 revisions, so the token cap is the only bound.
- (f) There is no wall-clock limit and no per-call timeout. A hung fetch or Ollama call stalls the cron run indefinitely.
- (g) There is no rough estimate of tokens, cost or run time for the hosted path.
- (h) The even split ignores data available before the fan-out. A Seed with no Releases in the window gets the same share as a busy one. The spec also doesn't say whether such a branch starts at all.

**[Major] M5. The local model's context and memory needs are asserted, not sized**
Lines: 45, 73, 76-77, 80. See also ADR-0011.
Discrepancy: One 9B model is expected to serve 7 parallel branches on a 16 GB GPU, but the spec sets no context length, no limit on page text, and no parallelism setting. Each branch's context holds:
- the Release notes;
- fetched page text, which is unbounded (docs pages can run to tens of thousands of tokens);
- tool schemas;
- the revision history, if line 80 reuses the Researcher's growing context.

KV-cache memory grows with context length times the number of parallel requests, so whether it "fits" (ADR-0011) depends on numbers the spec never gives. As far as I know, Ollama's default context is small and over-long prompts are silently truncated rather than rejected. That would drop the system prompt or the Release notes with no error.

Recommendation:
- State the context length and the number of parallel requests.
- Set a per-fetch text limit, enforced by code.
- Say whether a revision starts a fresh context holding only the Claim, the reason and the page.
- Check all of this on the target GPU during the first thin run.

**[Major] M6. Failure handling and data integrity are undefined**
Lines: 22, 28, 76, 84, 86, 111-112.
Discrepancy:
- (a) The spec doesn't say what happens when a Critic call errors or returns unparseable output, which is common with small models. It must fail closed: never default to "supported".
- (b) The footer (84) lists drops, budget hits, uncovered Releases, models and cost, but not failed branches. A failed Seed looks the same as a quiet week. Add a "failed" line with the reason.
- (c) Line 28 assumes failure isolation that the graph does not provide by itself. As far as I know, an exception in one LangGraph parallel branch fails the whole step unless the branch catches it. Each branch must therefore catch its own errors and return a failure record. Likewise the budget should end loops (ADR-0008), not LangGraph's recursion limit, which raises an error instead of degrading.
- (d) Data-loss risk: "replaces the run's rows and file" (86) doesn't say when the replacement happens. If old data is removed before the new run succeeds, a failed or budget-starved re-run destroys a good Report. Write the DB rows in one transaction at the end, and write the file to a temp file and rename it. The DB and the file can't be updated atomically together, so declare the DB the source of truth and render the file from it.
- (e) Two runs with the same key can run at once (a manual run during cron), and MCP reads while a run writes. Allow one run per key at a time and use SQLite's WAL mode.
- (f) Cron needs exit codes: non-zero on total failure, zero on a degraded success. The spec doesn't say what an all-failed run writes.

**[Major] M7. The Critic's input is too narrow for the Claims the spec asks for**
Lines: 9, 13, 25, 33, 77, 79. See also the GLOSSARY definition of Claim.
Discrepancy:
- (a) Story 9 (25) wants "why a change matters", drawn from release notes, PRs and blogs. But a Claim rests on one passage, and the Critic sees only that passage (79). A correct Critic must rule a cross-passage inference unsupported. So either Reports mostly restate release notes, or the Critic is lenient, which is exactly the failure the headline metric measures.
- (b) A Claim like "LangGraph 0.4 adds X" usually rests on a passage from the Release body that names neither the version nor the project. Those sit in the Release tag, title and repo. A Critic that sees only the passage should rule the Claim partly supported, which leads to a revision and then a drop. Correct Claims fail.

Recommendation: Give the Critic, and the blind labeller so the two stay matched (ADR-0005), a short header supplied by code: Source URL, page or Release title, tag and publish date. Also state in the Solution that a "why it matters" Claim needs a passage that states the reason.

**[Major] M8. The release coverage metric can be inflated or skewed**
Lines: 43, 59, 77, 96.
Discrepancy:
- (a) The Researcher tags each Claim with "the Release it's about" (77), and code counts coverage from that tag (59). Nothing checks the tag, because the Critic sees only the Claim and its Evidence. A mis-tagged Claim inflates coverage. Code can check this cheaply: the Source URL is that Release's page, or the Evidence appears in that Release's body or in a page it links to.
- (b) Several Seeds look like monorepos that publish one Release per package (please verify against a real past week). Coverage weights every Release equally, including bare version bumps. That pushes the Researcher toward filler Claims, and with about 3 fetches per Seed (M4a) the metric is capped by design.

Recommendation: Count Releases per Seed for a real past week before setting the budget. Define how empty or bump-only Releases count, for example exclude them or group them by package.

**[Major] M9. The eval is underpowered, and the label fallback is undefined**
Lines: 53-58, 95, 97. See also ADR-0005 and ADR-0011.
Discrepancy:
- (a) The dev/holdout ratio is not given. If the holdout is half the set, it has about 25 negatives. Three false accepts out of 25 (12%) has a 95% interval of roughly 4% to 30%. That is too wide to compare three models (58) or to detect the "large self-agreement gap" ADR-0011 would act on. Report intervals, state the ratio, and either put most negatives in the holdout or grow the number of negatives.
- (b) Perturbed negatives (wrong version, swapped feature) are easier to catch than real Researcher errors. Report the false-accept rate separately for real and perturbed negatives.
- (c) ADR-0005 says labels are discarded if agreement is "low". Neither the ADR nor the spec defines "low" or says what replaces the labels, and the spec (55, 97) leaves the rule out entirely. Without labels there is no headline number. Define a threshold and a fallback, for example the human labels the whole holdout of about 50-75 Claims. Stratify the 30-Claim audit: a random 30 would hold only about 10 negatives.
- (d) Say whether eval Claims are sampled from Researcher drafts before the Critic (the right population) or from final Reports (already filtered by the Critic, and so biased).
- (e) The summary check (82), which compares multi-sentence text against three Claims, is a different task and no eval covers it. Critic temperature is not specified, so Verdicts may vary from run to run.

**[Major] M10. Highlights rely on the LLM copying text word for word**
Lines: 38, 82, 110.
Discrepancy: An LLM "picks and quotes word for word". The test at line 110 uses a scripted fake, so it can't catch a real model paraphrasing. Unless the code checks this at run time, an altered quote is unchecked text in the most-read spot, which breaks ADR-0010.
Recommendation: Have the LLM return three Claim IDs. Code confirms each is supported and renders the stored text. Then there is nothing left to verify.

**[Major] M11. MCP search returns unchecked Claims by default**
Lines: 51, 86, 90.
Discrepancy: Story 35 (51) promises follow-ups "from checked material". But the Verdict filter is optional (90), and the store keeps unsupported and dropped Claims (86). An agent could repeat a Claim the Critic rejected, which is the failure the project exists to prevent.
Recommendation: By default return only supported, non-dropped Claims. Return others only on request, and mark them.

**[Major] M12. No success criteria or decision thresholds**
Lines: 9, 57, 59, 98, 137. See also ADR-0011.
Discrepancy: The spec defines metrics (false-accept rate, false-reject rate, coverage, cost) but no targets and no decisions those metrics drive. Examples: what false-accept rate is acceptable for the default Critic, what coverage is expected, what run time and cost to expect. ADR-0011 never defines a "large" self-agreement gap. Line 137 ("no numbers ... unless they come from eval results") reads as if it forbids stating targets at all.
Recommendation: Clarify that line 137 covers reported results, not targets. State targets, or at least the decision each metric triggers.

### Nits

**[Nit] N1. The window boundaries are undefined**
Lines: 20, 21, 68, 86.
The spec needs to define:
- the timezone (cron runs on local time; GitHub timestamps are UTC);
- whether each end of the window is inclusive or exclusive (otherwise a Release on the boundary appears in two Reports, or in none);
- which timestamp counts (published_at or created_at);
- whether drafts and pre-releases count.

The key (Watch, window end date) at line 86 ignores window length. If the length changes in the Watch file, a re-run overwrites a different window under the same key.

**[Nit] N2. Spec sections disagree on what a guard rejection does**
Lines: 32, 78, 80, 107.
Line 107 says an invented quote is "dropped without a Critic call". Lines 78 and 80 count it as unsupported and send it back for up to 2 revisions. Pick one: the choice changes budget use and test expectations.

**[Nit] N3. "Up to three" Highlights is really "exactly three"**
Lines: 38, 82, 84. See also GLOSSARY.
Highlights appear only with 3 or more supported Claims, and the summary is checked against "the three Highlighted Claims", so there are always exactly three. Say "three".

**[Nit] N4. The status line contradicts open prerequisites**
Lines: 3, 134, 135.
Line 3 says "ready-for-agent". Line 134 requires reconciling CLAUDE.md before /cycle starts, and line 135 invites reviewers to challenge three decisions. The status should reflect the open items.

**[Nit] N5. Record/replay keys are brittle**
Lines: 92, 114.
The key is a hash of the full request, so any prompt change invalidates every LLM recording. Seam 2 (114), the /cycle black-box contract, then fails until someone re-records with a live model and network. Any randomness in requests, such as generated IDs or timestamps, also breaks replay.
Recommendation: Normalise requests before hashing (drop auth, sort keys), version prompts together with their recordings, and document how to re-record.

I could not verify any library behaviour I cite, because no documentation tool was available. That covers LangGraph's handling of errors in parallel branches and its recursion limit, Ollama's default context length and truncation, and how often the Seed repos publish Releases. I used only the files supplied; CLAUDE.md was not among them, so I did not read it.

The biggest risk is that the guard (M3) and the per-Seed budget (M4) quietly gut coverage. Measure both in the first thin end-to-end run before building the eval set on top of them.

---

## Raw report: egm-structural (`structural-1-*`)

STRUCTURAL REVIEW: /home/ch40xx/Projects/research_agent/.scratch/watch-v1/spec.md (lines 1-137)
Standard: /home/ch40xx/.claude/plugins/cache/egm/egm/0.2.0/resources/document_standards/feature-spec-standard.md
I read every required file: the persona, the standard, the target, GLOSSARY.md and ADR-0001 through ADR-0011.

Verdict: the spec does not pass the standard. Two mandatory sections are missing, and the same rules are stated in several places that now disagree.

Heading structure that passed: there is one H1 (line 1) and seven H2s (lines 7, 11, 15, 66, 102, 119, 132). No heading level is skipped and no headings are out of order. All 11 ADRs are cited, and each citation matches the ADR's subject.

Standard section mapping:
- Problem Statement: present at line 7.
- Goals & Non-Goals: covered by Solution (11), User Stories (15) and Out of Scope (119).
- Proposed Architecture: covered by Implementation Decisions (66).
- Alternatives Considered: missing.
- Risks & Mitigations: missing.

**1. Blocker: there is no Alternatives Considered section** (whole document; lines 5, 61, 68, 70, 78, 86, 92, 135)
The standard's Alternatives Rule says a spec fails if it proposes a single path without showing that other designs were considered and rejected for stated reasons. The spec has no such section. It points to the ADRs instead (line 5). The ADRs do list "Considered Options" for the decisions they cover, but three decisions are not in any ADR, and line 135 admits it: the verbatim Evidence guard (line 78), the even per-branch budget split (line 70) and record/replay (line 92). No alternatives for these exist anywhere. Two more choices also have no alternatives anywhere: TOML plus pydantic for the Watch file (line 68), and SQLite for the store (line 86). ADR-0006 is cited there, but it only covers the re-run key, not why SQLite was chosen. These gaps also break the spec's own user story 45 (line 61), which says every design choice has an ADR naming the rejected alternative.
Fix: add an "## Alternatives Considered" section. Give each decision a row: the decision, the rejected options with reasons, and the ADR link. Write alternatives (or ADRs 0012 onward) for the five uncovered choices.

**2. Blocker: there is no Risks & Mitigations section, and security is not covered anywhere** (whole document)
The standard's "Risks & Limits" section says a spec must name failure modes, security implications and scalability limits, and how each is handled. Failure modes are covered, but scattered across many lines:
- one Seed failing: 28, 111
- running out of budget: 43, 70, 84
- invented Evidence: 32, 78
- a Critic that passes its own model's text: 58, 95
- labels leaking the answer: 54, 97
- replaying a request that was never recorded: 92

Security has no content at all. Examples a fresh reader would expect covered:
- The Researcher can fetch any URL (line 77), including pages found by search. A hostile page could try to steer it (prompt injection) or point it at local services.
- The recorder "saves each request and response" (line 92), and recordings are used as offline test data (line 47). The spec does not say whether the hosted model key, the Tavily key or the GitHub token (lines 30-31) are removed before saving.

Scalability limits are also unstated:
- The 16 GB VRAM limit on parallel branches comes from ADR-0011 but is not in the spec.
- Each Seed's budget share shrinks as Seeds are added. With the defaults, 7 searches are split across 6 Seeds (line 70).

Some failure modes have no stated result for the user:
- The spec does not say what the Report or footer shows for a Seed that failed (line 28; the footer list at line 84 leaves it out).
- The guard can reject real quotes when the fetched HTML text differs from the release notes (line 78). This is a false-reject risk.

Fix: add "## Risks & Mitigations" and gather the scattered items there as one entry per risk (risk, mitigation, where it's handled), then add the missing security and scale entries.

**3. Major: line 3 says the spec is ready, but the body lists open items** (lines 3, 132-137)
Line 3 says "Status: ready-for-agent". But Further Notes has two open items:
- a prerequisite to settle before work starts: "Reconcile it ... before `/cycle` starts" (line 134)
- an open request for review: "Challenge any of them in review" (line 135)

A builder agent that only reads the status line will start before these are settled. Further Notes is also a catch-all. It mixes build process (134), open design decisions (135), sequencing advice (136) and a documentation rule (137). The rule at line 137 repeats line 98 and story 44 (line 60).
Fix: move lines 134-135 into an "## Open Questions" section, or into the new Alternatives section. Either set Status to something like "in-review" until they are settled, or settle them first.

**4. Major: rules are repeated in several sections, and the copies now disagree**
The same rule appears in the Solution, User Stories, Implementation Decisions and Testing Decisions sections. Three of these have already drifted apart:
- Evidence guard: lines 78 and 80 say a guard rejection counts as "unsupported" and goes back to the Researcher for up to 2 more tries. Line 107 says the Claim "is dropped without a Critic call", meaning it is dropped at once. Line 32 only says "rejected". A test writer cannot tell which behaviour is correct.
- Number of Highlights: lines 13 and 38 (and the glossary, line 32) say "up to three". Lines 82, 84 and 110 say "the three Highlighted Claims", "≥3" and "three picked". So it is unclear whether the selector may pick fewer than three when three or more are available.
- Dropped Claims in the footer: lines 13 and 84 say the footer *lists* dropped Claims. Line 21 (story 21) and line 108 say it *counts* them.

Fix: make Implementation Decisions the only section that states rules. User stories should state the need, and tests should refer back to the decision. Then settle each of the three conflicts.

**5. Nit: the standard's section names are not used, and Out of Scope is far from the goals** (lines 11, 15, 66, 119)
The content exists under other names: "Solution" and "User Stories" cover goals, "Out of Scope" covers non-goals, and "Implementation Decisions" covers architecture. But the non-goals at line 119 come about 100 lines after the goals they limit. There is also no short goals list and no success bar. For example, the spec never states a target false-accept rate or coverage rate. Line 9 only asks for "a number".
Fix: move Out of Scope up next to Solution, or rename the sections to match the standard. Consider a three-to-five-line Goals list.

**6. Nit: the two longest sections have no sub-headings** (lines 15-64, 66-100)
- Implementation Decisions uses bold lead-ins at the start of paragraphs ("**Watch.**", "**Ports.**" and so on) instead of H3 headings. These cannot be linked to and do not appear in a table of contents. The lead-in style also varies: line 94 puts the ADR references inside the bold lead-in, other lines put them in the text, and line 90 puts qualifiers in brackets.
- The paragraph at line 82 has no lead-in. It mixes merging, LLM call sites and the summary check.
- Highlights, the most complex rule, is split between line 82 (under Graph) and line 84 (under Report).
- Record/replay (line 92) sits five subsections away from Ports (line 72), even though line 72 says the ports are the record/replay boundary.
- The 48 user stories are one flat list mixing six personas. Lines 17-48 are the Watcher, 49-52 MCP client user, 53-60 evaluator, then single stories for the other personas.

Fix: use H3 headings, put the Highlights rule in its own subsection, move Record/replay next to Ports, and group the stories by persona under H3s.

**7. Nit: references are not links, and one path does not exist** (line 5 and every ADR citation)
Line 5 gives `docs/adr/0001` through `0011` as code text. There is no file at that path; the real file is `docs/adr/0001-watch-is-data.md`. The spec lives at `.scratch/watch-v1/`, so a working link would need `../../docs/adr/...`. None of the roughly 20 "(ADR-00NN)" citations is a link (lines 68, 70, 73, 74, 76, 79, 82, 86, 88, 94, 100, 121-127, 130). This matters more because the spec relies on the ADRs for its alternatives (see finding 1).
Fix: turn the ADR citations and GLOSSARY.md into relative Markdown links.

**8. Nit: some wording breaks the glossary, even though line 5 claims to follow it**
- Line 9 says "the checker". The glossary lists "checker" as a word to avoid for Critic.
- Lines 32 and 107 say "invented quote(s)". The glossary lists "quote" as a word to avoid for Evidence.
- Line 82 uses a lower-case "claim" and "passage" in place of the defined terms.
- "Watcher", the main persona (lines 17-47), is capitalised like a defined term but is not in GLOSSARY.md.

**9. Nit: some terms are not defined for a fresh reader** (lines 73, 97, 114, 116, 130, 134, 135)
"Project 1" (only ADR-0007 says it is triage_agent), "`/cycle`", "the grill", "builder brief" and "the agent-hierarchy discussion" are never explained. The standard's core test is a reader who doesn't know the codebase. Line 73 relies on "the client copied from Project 1" to describe the LLM port.

**10. Nit: formatting is inconsistent**
- Lists start straight after a paragraph with no blank line (72→73, 76→77, 94→95). The nested list at 106-113 is indented 2 spaces. Both render correctly on GitHub but break in Python-Markdown and MkDocs.
- The bold lead-ins in Testing Decisions use three different styles (line 104 "**X:**", line 105 "**X.**", line 115 "**X**").
- Numbers are written differently: "two revisions" (13), "2 revise rounds" (36, 80), "three" (40), "≥3" (84).
- The Solution section (line 13) is a single 11-sentence paragraph describing the whole flow. A numbered sequence would scan better.

Not checked: whether the design itself is right beyond what the standard requires. The security and scale examples in finding 2 only show that content is missing; they are not a full security review. The conflicts in finding 4 need the author to decide the intended behaviour.

---

## Raw report: egm-style (`style-1-*`)

Style review of /home/ch40xx/Projects/research_agent/.scratch/watch-v1/spec.md (lines 1-137)

The review is complete. I read the persona, the whole spec, /home/ch40xx/Projects/research_agent/GLOSSARY.md and ADR-0001 through ADR-0011 in /home/ch40xx/Projects/research_agent/docs/adr/. Severities are plain words rather than the requested emojis, because my instructions bar emojis.

**Result:** 0 Blockers, 10 Majors, 12 Nits. The prose is mostly dry and direct. The main problems are:
- **Rules stated two ways:** several rules are written differently in different sections.
- **Overclaims:** some claims promise more than the design delivers.

### Majors

**1. Major, line 3 (with lines 134-135). Action: CALIBRATE or RELOCATE.**
- "Status: ready-for-agent" says builders can start now.
- But line 134 says CLAUDE.md must be reconciled "before `/cycle` starts", and line 135 asks reviewers to challenge three decisions.
- A builder who reads only the status line will start before either is settled.
- Fix: put the line-134 precondition next to the status, or change the status.

**2. Major, line 5 (with lines 61, 70, 78, 92, 135). Action: CALIBRATE.**
- Line 5 says "Decisions trace to `docs/adr/0001` through `0011`." Not all of them do.
- Line 135 admits three decisions were added while writing, and none has its own ADR:
  - the verbatim Evidence guard (line 78)
  - the even budget split per branch (line 70)
  - record/replay (line 92)
- What the ADRs actually say: ADR-0009 only says "its share". ADR-0002 only says unit tests replay recorded search responses.
- Line 70 ends the paragraph that brings in the even split with "(ADR-0008)". That reads as if ADR-0008 covers the split, and it doesn't.
- Story 45 (line 61) requires every design choice to have an ADR naming the rejected alternative, so the spec breaks its own rule.
- Fix: narrow line 5 to exclude the three items in Further Notes, or write those ADRs.

**3. Major, lines 13 and 38 vs lines 40, 82, 84, 110. How many Highlights.**
- Lines 13 and 38 say Highlights are "up to three" Claims. The glossary and ADR-0010 say the same.
- The rest of the spec means exactly three or none:
  - Lines 40 and 84 show Highlights only when there are at least three supported Claims.
  - Line 82 checks the summary against "the three Highlighted Claims".
  - Line 110 tests "three picked".
- "Up to three" invites a build that shows one or two.
- Fix: say "exactly three, or none when fewer than three are supported" everywhere.

**4. Major, lines 78 and 80 vs line 107 (and line 32). What happens to a Claim the Evidence guard rejects.**
- Line 78: a guard rejection "counts as unsupported".
- Line 80: an unsupported Claim goes back to the Researcher for up to 2 rounds. Read together, a guard rejection should trigger a revision.
- Line 107's test says "an invented quote is dropped without a Critic call". Elsewhere "dropped" means final removal after the revise rounds.
- A builder can read this as "drop at once" or "revise, then drop".
- Fix: state which one, and keep "dropped" for final removal only.

**5. Major, lines 9, 13, 37, 84, 108. What the footer says about dropped Claims.**
- Five places give four different versions:
  - line 9: "what was dropped and why"
  - line 13: "listing what was dropped"
  - line 37: "count dropped Claims"
  - line 84: "lists dropped Claims" (no reasons)
  - line 108: "dropped and counted"
- The code and the tests can disagree on whether the footer shows a count, a list, or a list with reasons.
- Line 37 also says the count shows "how much the Critic cut". Claims removed by the Evidence guard never reach the Critic.
- Fix: pick one version, and say "how many Claims were dropped".

**6. Major, line 42 vs line 70. Action: CALIBRATE.**
- Story 26 says "a run never spends more than I allow".
- Line 70 says that after a branch reaches its share, "its drafted Claims still go to the Critic". Those Critic calls spend tokens after the token cap.
- Search and fetch counts can be hard limits. The token cap, as designed, cannot.
- Fix: narrow the claim to "stops gathering at a limit", or say the cap leaves room for the final Critic pass.

**7. Major, line 72. Action: CALIBRATE.**
- "Everything outside the process goes through two ports" is false.
- None of these goes through a port:
  - the SQLite store (line 86)
  - the Report file (line 84)
  - the Watch file (line 68)
  - environment variables (line 46)
- Seam 1 (line 105) uses a real store.
- This sentence defines the test and replay boundary, so it must be accurate. Fix: "Every network call (LLM, GitHub, Tavily, page fetch) goes through one of two ports."

**8. Major, line 13. Action: CALIBRATE.**
- "against hand-audited labels" overstates how much of the labelling is human.
- Lines 53-55 and 97: a blind Claude labeller produces the labels. The user labels only about 30 of about 150 Claims.
- Fix: "against model labels checked on a human-labelled sample".
- The rest of the sentence ("and the Report's coverage...") reads as if coverage were also measured against labels. Split it into its own sentence.

**9. Major, line 55. Action: CALIBRATE.**
- Story 39 ends "so that I know whether the model labels can be trusted", but gives no agreement measure or pass mark.
- ADR-0005 only says the labels are thrown out if agreement is "low".
- This decision protects the headline number, so it needs a measure and a threshold, e.g. "agreement of at least N% on the audit sample".

**10. Major, lines 70 and 74. Budget numbers are incomplete.** Each gap leaves a builder to guess a number or a rule:
- The token cap has no default, while every other limit has one.
- "Its own fixed share (default 3 searches, 8 fetches)": a value can't be both fixed and a default.
- "The rest is split evenly" doesn't say which limits are split. Tokens are not mentioned, and revise rounds are per Claim.
- It also doesn't say how to round: 7 searches and 22 fetches don't divide evenly across 6 Seeds.
- "Per-run defaults" includes "2 revise rounds per Claim", which is a per-Claim limit.
- Line 74 says all three Web operations count against the budget. No limit covers Releases calls, and line 76 fetches Releases before the branches exist.

### Nits

**11. Nit. Glossary drift, even though line 5 says "Vocabulary follows GLOSSARY.md".**
- Line 9 "the checker": "checker" is on the Critic's avoid list.
- Lines 32 and 107 "quote(s)": "quote" is on the Evidence avoid list.
- Line 9 has lowercase "source" and line 82 lowercase "claim".
- "label" (lines 13, 54-55, 59-60, 97) is on the Verdict avoid list but is used here for ground-truth Verdicts. Add a glossary entry for Label.
- "Watcher" (lines 17-47) is not defined anywhere.
- Line 82 calls Claims the summary's "Evidence". The glossary defines Evidence as a passage quoted from a fetched Source.

**12. Nit. Terms a new reader can't look up.** Define each on first use:
- "Project 1" (lines 73, 116, 130); ADR-0007 calls it triage_agent.
- "the existing HTTP client" (line 74)
- "a Send" (line 76)
- "builder brief" (line 97)
- "/cycle" and "black-box tester" (lines 114, 134)
- "the grill" (line 135)
- "slicing" and "thin end-to-end run" (line 136)
- "X" (line 121)
- "self-agreement" (line 58); only ADR-0011 explains it.
- "master/worker" (line 134); "worker" is also on the Researcher's avoid list.

**13. Nit. Several names for one thing.** Pick one name and one number style for each:
- "recall" and "release coverage" (lines 13, 59, 88, 96, 115)
- "revisions", "revise rounds" and "revision history" (lines 13, 36, 70, 80, 86)
- "date" (lines 23, 50, 90) and "window end date" (lines 21-22, 84, 86)
- "two" and "2", "three" and "≥3" (lines 13, 36, 70, 80, 84)

**14. Nit. Absolute claims the design doesn't guarantee. Action: CALIBRATE.**
- Line 9 "state ... that the source never said": change to "can state".
- Line 24 "the same every run": GitHub Releases can be edited or deleted later.
- Line 33 "can't be swayed": change to "doesn't see the Researcher's reasoning". The Claim text itself comes from the Researcher.
- Line 36 "a run always ends": change to "the revise loop always ends".
- Line 43 "always produces something": change to "still writes a Report".
- Line 56 "can't overfit": change to "isn't tuned on the reported split".

**15. Nit. Vague or emotive wording.**
- Line 38 "in seconds": DROP.
- Line 39 "most-read text": no reading data supports this. CALIBRATE to "the first text".
- Line 40 "and honest": DROP.
- Line 53 "enough negatives": not quantified, and the dev/holdout split (line 56) has no ratio. CALIBRATE.
- Line 58 "several models": the spec names exactly three.
- Line 13 "small file": say "TOML file".
- Line 92 "fails loudly": state what happens, e.g. it raises an error naming the unrecorded request.

**16. Nit. Lines 45 and 48, "costs nothing". Action: CALIBRATE.**
- Runs still spend Tavily searches, and the footer reports an estimated cost (lines 44, 84).
- Fix: say "no model API charges".
- Line 129 "with host Ollama" reads as a requirement, but line 46 allows hosted models for both roles.

**17. Nit. Repeated content.**
- Line 32: "without an LLM call" and "for free" say the same thing. DROP "for free".
- Line 80: "dropped and recorded as dropped" can be "dropped and recorded".
- Line 82: "each justified": DROP. The text in parentheses already justifies each one.
- Lines 98 and 137 state the README-numbers rule twice, and line 137 extends it to "docs". Keep one, with one scope.
- Lines 100 and 127 both say there is no approval gate.

**18. Nit, line 136.** The label "Eval ground truth first" contradicts the sentence after it, which puts a thin end-to-end run first. Relabel it, e.g. "Eval before prompt tuning".

**19. Nit, line 68.** The Seeds are given as short names, but the field is owner/repo, and "the MCP python-sdk" is ambiguous. Give owner/repo for all six.

**20. Nit, line 1.** Most readers take "cross-checked" to mean checking against a second Source, which line 125 puts out of scope. Say "Critic-checked".

**21. Nit, line 95.** Change "not-supported Claims" to "Claims labelled not supported", as ADR-0004 words it.

**22. Nit, line 86.** In "every Verdict and its revision history", "its" could mean the Verdict or the Claim.

I did not check CLAUDE.md, the Project 1 files, the model names or Tavily pricing; none was in the supplied context. Majors 3-5 contradict each other inside the spec. If they aren't fixed before handoff, a builder agent will resolve them arbitrarily.

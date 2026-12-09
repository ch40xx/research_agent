### What this proposes

The spec proposes a command-line tool that writes a weekly, fact-checked markdown Report on a topic, starting with the agent-framework ecosystem. The user describes a "Watch" in a TOML file: a Topic, a list of GitHub repos called Seeds, a time window and a spending budget. One command, run by hand or from cron, fetches each Seed's GitHub Releases for the window. A LangGraph graph then runs one LLM "Researcher" per Seed plus one open-ended "Discovery" researcher. Each one writes short Claims that quote a passage from a page it fetched itself.

Code first checks that each quote really appears in the page. Then a separate LLM "Critic", which sees only the Claim and the quote, rules on it. A Claim that fails can be revised up to two times, then it is dropped. The Report has three Highlights and a checked summary, one section per Seed, a "New this week" section and a footer listing drops, budget hits, models and cost. Runs are stored in SQLite and exposed through a read-only MCP server. A separate eval measures how often the Critic accepts false Claims, using about 150 labelled Claims, and how many of each Seed's Releases the Report covers.

### How the existing system works, per this document

The document describes very little existing system. Watch v1 appears to be a new codebase. It says an earlier "Project 1" exists. Watch v1 copies Project 1's LLM client, which already logs model, tokens, latency and cost, and extends it for per-role models and tool calling. Project 1 also has test patterns to reuse: scripted fake completions, a fastmcp stdio client and metric tests. The spec mentions an "existing HTTP client" that Tavily search will run over, but does not say whether it lives in this repo or in Project 1. On the build side, the project CLAUDE.md currently says the main agent writes code directly, and a `/cycle` workflow with a "black-box tester" is expected to build the work.

---

# Stage 6: Comprehension Test

- **Target:** `.scratch/watch-v1/spec.md`. FeatureRange is lines 1–137. There is no DetailedRange.
- **Reviewer:** `egm-comprehension` (Mode: REVIEW), with no document standard and no context files. It read only the spec.
- **Result:** no Blockers (every section could be paraphrased), 8 Major and 10 Nit.
- **Author check:** the two paraphrase sections above are the reviewer's reading of the spec. If either one misstates what you meant, count that as a finding too.

## Notes from the orchestrator

- **Checked by hand:** findings 2 and 3 are real contradictions in the text.
  - Line 107 says "an invented quote is dropped without a Critic call". Lines 78 and 80 say a guard rejection counts as unsupported and goes back for revision.
  - Line 108 says "rejected twice means dropped". Line 80 says "at most 2 rounds" of revision.
- **Line numbers:** some references to user stories use the story number instead of the line. For example, the "line 16" in finding 2 is story 16, which is line 32.
- **Overlap with Stage 5:** findings 5 (budget), 6 (Discovery), 11 (Highlights wording), 14 (a failed Seed) and 15 (replay scope) repeat Stage 5 findings. A third reader reaching the same points without the context files confirms them.

## Findings

**1. Major. Lines 73, 74, 116, 130: "Project 1" and "the existing HTTP client"**
These are the only description of existing code, and neither is explained. A new reader does not know what Project 1 is, where it lives, what its LLM client does beyond logging, or how much work "extended to a per-role model ... plus tool calling" (line 73) involves. "The existing HTTP client" (line 74) could belong to this repo or to Project 1. Lines 116 and 130 assume the reader can find Project 1's test files and knows why a shared package was ruled out. One sentence plus a path or link would fix this.

**2. Major. Lines 16, 78, 80, 107: does a failed Evidence check drop the Claim or send it back for revision?**
Line 78 says the guard's rejection "counts as unsupported". Line 80 says an unsupported Claim goes back to the Researcher for up to 2 rounds. So a guard rejection should start a revision. But the test on line 107 says "an invented quote is dropped without a Critic call", which means it is dropped at once. Line 16 only says "rejected", not dropped. A reader cannot tell which behaviour is intended.

**3. Major. Lines 20, 70, 80, 108: how many revisions a Claim gets is unclear**
Lines 20, 70 and 80 allow "at most 2 revise rounds, then a drop". Read literally, that is: draft rejected, revision 1 rejected, revision 2 rejected, then drop. That is three rejections. The test on line 108 says "rejected twice means dropped", which allows only one revision. The spec never defines what one "round" counts, so the maximum number of Critic calls per Claim cannot be worked out.

**4. Major. Lines 18-19, 25, 35, 80, 95: how a "partly supported" Claim is handled in a real run**
The Verdict has three values (line 18). Line 95 says that in the eval, partly supported counts as not supported. For the run itself, line 80 only says "a Claim not supported goes back", and it is unclear whether that includes partly supported. Line 35 ("narrow the Claim") suggests it does. The spec never says outright whether a partly supported Claim can appear in the Report, or only fully supported ones. Line 25 just says "one Claim per bullet".

**5. Major. Lines 26-27, 70, 74, 76: the budget's accounting rules are missing**
- The token cap has no default value. It is not stated whether it is split between branches like searches and fetches, or whether Discovery gets a share of it (line 70).
- Line 74 says all three web operations, including fetching Releases, count against the budget. But the budget only lists searches and page fetches. Releases are fetched by plain code before the branches start (line 76), so it is unclear which allowance they use and whose share pays for them.
- After Discovery's share, the remaining 7 searches and 22 fetches do not divide evenly across 6 Seeds (line 70). How remainders are handled is not said.
- Line 70 says that when a branch hits its limit, its drafted Claims "still go to the Critic". That seems to conflict with line 26 ("a run never spends more than I allow"), especially for the token cap. It is also unclear whether revisions can still fetch pages after a branch has used its fetches.

**6. Major. Lines 13, 29-30 (user stories), 76: how Discovery finds "things no Seed covers"**
Line 13 promises that Discovery finds things no Seed covers, and story 13 (line 29) says "new projects ... I didn't know to watch". The spec never explains how Discovery avoids repeating what the Seed branches report. It does not say whether the Seed list is passed to Discovery, whether duplicates are removed when branches merge, or what Discovery searches for beyond the Topic string.

**7. Major. Lines 42, 53-54, 88, 97: several eval terms are used without explanation**
- "Self-agreement" (line 42) is never defined. The reader has to guess why the third model must be "non-Claude". Presumably the labeller is Claude (line 97), and the Researcher and Critic share a default model (line 73), but the spec never connects these.
- "Perturbed copies of true Claims" (line 53): the spec does not say how Claims are perturbed, or whether code or an LLM does it. The CLI's "generate perturbed Claims" (line 88) does not say either.
- Workflow gap: line 88 has a command to export Claims for the blind labeller, but no command to import its labels. Only the human audit sample has an import step. The reader cannot tell how the labeller's labels get back into the system, or how the labeller "subagent" (line 97) is run, and by whom.

**8. Major. Lines 3, 97, 114, 134-135: build-process vocabulary is undefined**
`/cycle`, its "black-box tester", "master/worker", "briefs", "builder brief", "vertical slices", "the grill" and "the agent-hierarchy discussion" are used without definition. Two of these affect the spec itself, not just the process. Seam 2 is defined as "the contract `/cycle`'s black-box tester uses" (line 114), and the holdout rule is stated in terms of a "builder brief" (line 97). Line 135 relies on "the grill" to mark which decisions were not reviewed. A reader can partly piece "brief" together from line 134, but the rest needs a definition or a link.

**9. Nit. Lines 3, 134: the status conflicts with an open item**
The spec is marked "ready-for-agent" (line 3), yet line 134 says CLAUDE.md must be reconciled before `/cycle` starts. A reader cannot tell whether that blocks the status. The spec also never explains what "ready-for-agent" means.

**10. Nit. Line 5, lines 15, 31, 38, 44, 121-122: reliance on GLOSSARY.md, and terms that slip**
Most capitalized terms can be understood from context. "Watcher" is never defined. "Seed" is used from line 13 but only defined on line 68. "Source" has two meanings: the page a Claim cites ("Source URL", line 31) and a category of origin ("X as a Source", "research papers as a Source type", lines 121-122). Lowercase "source" on lines 38 and 44 means where a label came from, which is a third meaning. ADR references are pointers only, which is fine because the reasoning is mostly given inline.

**11. Nit. Lines 13, 22 vs 24, 82, 84, 110: "up to three" Highlights vs exactly three**
Lines 13 and 22 say "up to three supported Claims". Lines 24 and 84 say there are no Highlights unless at least 3 Claims are supported. Lines 82 and 110 speak of "the three Highlighted Claims" and "three picked". This reads as exactly three, so "up to" is misleading.

**12. Nit. Lines 29-30, 73, 82: which model runs Highlights selection and the summary**
Line 82 lists four places that call an LLM, but only two roles (Researcher, Critic) have model settings (lines 30, 73). The spec does not say which role's model picks the Highlights or writes the summary.

**13. Nit. Lines 39, 82: the summary check stretches the definition of Evidence**
Elsewhere, Evidence is a verbatim passage from a fetched page. For the summary, the "Evidence" is the three Highlighted Claims. The spec does not say whether the verbatim guard applies here, or whether a partly supported summary counts as a failure (line 24 says only "fails").

**14. Nit. Lines 12, 84, 111: how a failed Seed shows in the Report**
Story 12 promises that one Seed failing does not stop the others. The spec never says what the failed Seed's section or the footer shows. The footer contents on line 84 cover budget hits and uncovered Releases, but not failures.

**15. Nit. Lines 47, 92, 114: replay and the MCP server**
The MCP server only reads the store and makes no calls through the ports (line 90). Yet lines 47 and 92 say record/replay is what lets "the CLI and MCP" run offline, while line 114 tests MCP against a seeded store. Replay seems to matter only for the CLI.

**16. Nit. Lines 59, 88, 96, 117: how the recall eval and `make eval` relate**
Release coverage is a per-Report figure. The spec does not say what the "recall" eval command runs on: stored runs, a replay directory or a fresh run. `make eval` (line 117) appears only once, and its link to the CLI's eval command (line 88) is not stated.

**17. Nit. Line 61: the "interviewer" persona**
An "interviewer reading the repo" appears as a stakeholder with no explanation. It suggests the repo is meant as a portfolio piece, which matters for why ADRs must name rejected alternatives, but the spec never says so.

**18. Nit. Lines 74, 76: external and library names**
"Tavily" (line 74) has no description or link. "Send" (line 76) is a LangGraph API term, but it is capitalized like the project's own vocabulary. A short gloss such as "LangGraph's Send API for parallel branches" would avoid confusion.

No section was impossible to paraphrase, so there are no Blockers. The weakest part is how the existing system works (finding 1). My paraphrase of it is inferred from scattered mentions, not from a description in the document.

I did not read GLOSSARY.md or ADR-0001 to ADR-0011, as instructed. Some Nits (especially 10 and 18) may already be covered there. The Majors are contradictions or gaps inside the spec itself, so the glossary would not fix them.

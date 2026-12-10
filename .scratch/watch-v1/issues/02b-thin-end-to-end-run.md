# 02b: Thin end-to-end run: Researcher, guard and Critic

**What to build:** The first run with checked Claims. For every Seed with Releases:
1. a Researcher drafts Claims from the Release notes;
2. code checks each Claim's Evidence;
3. the Critic rules on it;
4. the Report shows the supported Claims under their Release tags.

Every bullet is a Claim the Critic ruled supported. Spec: Graph (Researcher, Guard, Critic), Report; Interfaces > Model replies, Claims checks and drafts, Guard matching, Run entry point, When no Report is written, Report layout. ADRs 0003, 0009, 0012, 0015. Stories 15–18, 25.

**Blocked by:** 02a.

**Status:** ready-for-agent

- [ ] Graph (LangGraph):
  - plain code fetches the Releases, then `Send` starts one branch per Seed that has Releases;
  - each branch is one node that runs a compiled branch subgraph (Researcher → guard → Critic) and catches any exception into a `Failure`;
  - within a branch, calls run one after another.
- [ ] The shared state lists `claims`, `failures` and `usage` use `Annotated[list, operator.add]`. Parallel writes to a plain key raise `InvalidUpdateError`.
- [ ] Step limit:
  - each invoke passes an explicit `recursion_limit`: the longest legal path plus headroom, as in Project 1's `recursion_limit_for` (`/home/ch40xx/Projects/triage_agent/src/triage_agent/graph/build.py`);
  - a test checks that the longest path fits;
  - a branch that hits its limit fails as a branch;
  - the top-level graph hitting its limit means no Report and a non-zero exit.
- [ ] Researcher (no fetch or search yet):
  - it gets the Release notes and the `submit_claims` tool (Interfaces > Model replies);
  - code assigns `<branch>-<n>` IDs;
  - its prompt says not to state version numbers;
  - a reply with no tool call gets one reminder, and a second one ends drafting;
  - malformed tool-call JSON counts as a reply with no tool call (user, 2026-12-09); `chat()` must not raise `JSONDecodeError` out of the port;
  - the node catches its own model error and ends the branch with a failure record, keeping the Claims already supported.
- [ ] Guard:
  - `normalise` and `evidence_found` exactly as in Interfaces > Guard matching. Start from Project 1's `_norm` and `quoted_in` in `/home/ch40xx/Projects/triage_agent/src/triage_agent/text.py`.
  - A Release-sourced Claim's Source URL is the Release page, which counts as shown. Its Evidence is matched against the named Release's notes.
  - A failed check is stored with `by = guard`, result `unsupported` and the matching reason. There is no Critic call.
- [ ] Critic:
  - it gets one Claim and its Evidence as delimited data, not as instructions;
  - it replies with the Verdict schema through `chat(..., schema=...)`;
  - a model error or an invalid reply is stored as `unsupported`, with the error as its reason.
- [ ] Only supported Claims render, under their Release tag (Interfaces > Report layout). Rejected Claims aren't revised yet (ticket 03); they just don't render.
- [ ] Each branch logs one line: `guard_rejected=<k> of <n>`.
- [ ] A `make smoke` target runs tests marked `ollama`. They are excluded by default with `addopts = "-m 'not ollama'"`, as in Project 1. One marked test runs the CLI against a real Seed.
- [ ] Direct tests: `normalise` (each mapping) and `evidence_found`.
- [ ] Seam 1 tests with scripted fakes:
  - a supported Claim renders under its tag;
  - a guard rejection never reaches the Critic;
  - a Critic error counts as unsupported;
  - two Seeds both report, so the merge works.
- [ ] README:
  - how to run against local Ollama;
  - **required:** set `OLLAMA_CONTEXT_LENGTH` and `<ROLE>_CONTEXT_LENGTH` to the same value, large enough for several fetched pages;
  - no performance numbers.

**Watcher step (outside the checklist):** run `make smoke` against one real Seed on local Ollama. Note two things in `docs/PROGRESS.md`:
- the `guard_rejected` lines;
- whether the context warning fires on an over-long prompt.

This is the measurement ADR-0012's fuzzy-matching option waits on.

## Contract
- Same CLI as 02a.
- Interfaces:
  - Model replies (`submit_claims`, the Critic schema);
  - Claims, checks and drafts;
  - Guard matching;
  - Run entry point (`RunResult.claims` with their checks);
  - When no Report is written (step limit);
  - Report layout.
- Pure functions: `normalise`, `evidence_found`.
- Log line per branch: `guard_rejected=<k> of <n>`.
- Module paths (pinned after the 02b black-box tests):
  - `research_agent.guard`: `normalise(text)`, `evidence_found(evidence, text)`;
  - `research_agent.claims`: `SubmitClaims`, `Verdict`, `ClaimRecord`, `Failure`;
  - `research_agent.graph`: `build_graph(llm)`, `build_branch_graph(llm)`, `recursion_limit_for(steps)`;
  - guard log on logger `research_agent.guard.<branch>`.

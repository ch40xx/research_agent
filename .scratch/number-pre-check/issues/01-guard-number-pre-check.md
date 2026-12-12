# 01: The guard rejects a Claim whose numbers the Evidence doesn't state

**What to build:** in a run, a Claim that passes every existing guard check but cites a number (written in digits) its Evidence doesn't state is rejected by the guard with the reason `numbers not in evidence: <n1>, <n2>`, is never sent to the Critic, and goes back to the Researcher in the revision round like any other guard rejection. Applies to Seed and Discovery branches. Spec: `.scratch/number-pre-check/spec.md` (Guard stories 1-13, Implementation Decisions: number rule, guard step, existing tests, replay fixtures, scope). Decision: ADR-0022.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] A pure number rule in the guard module returns the Claim's numbers the Evidence doesn't state, in Claim order, duplicates removed; tokenizer reused from tag `critic-details-miss` (guard normalisation, commas between digits removed, maximal `digits(.digits)*` runs, set membership against the Evidence's tokens).
- [ ] Table-driven unit tests cover stories 4-7 (`1.8` vs `1.8.3`, `3` vs `13`, `v1.8.2`, `alpha.3`, `langchain-core==1.8.3`, trailing `.`, `1,000` vs `1000`), duplicates once, order kept, no numbers = pass.
- [ ] The branch graph's guard step runs the rule only when the existing guard finds nothing; the existing guard function keeps its signature and reasons. A failure goes through the existing reject path (status dropped, rejected_by `guard`, check result `unsupported`, exact reason text); `guard_rejected=` counts it.
- [ ] Graph tests with fake LLM/web: rejected with the exact reason and no Critic call; the revision turn shows the reason; a revised Claim without the number reaches the Critic; an evidence-not-found Claim gets only that reason; a Discovery Claim is checked; a Claim naming its Release tag that the Evidence lacks is rejected.
- [ ] Existing tests whose fake Claim/Evidence trip the rule (e.g. black-box 06's `claim-v<tag>` Claims) get only their fake data changed, never assertions.
- [ ] If the thin-run replay test breaks, it is marked as an expected failure with a reason pointing to Ship gate step 4; the fixture is not edited.
- [ ] Check passes: `uv run ruff check . && uv run ruff format --check . && uv run pytest -q`.

## Contract
- `research_agent.guard.missing_numbers(claim: str, evidence: str) -> list[str]`: numbers in the Claim the Evidence doesn't state; `[]` means pass.
- `research_agent.graph.build_branch_graph(llm, web, revisions=2)`: driven with scripted fake LLM/web as in the existing black-box graph tests; observe stored records (status, rejected_by, last_reason, checks), Critic calls, and the revision turn's content.
- Rejection reason: `numbers not in evidence: ` + missing numbers joined by `, `.

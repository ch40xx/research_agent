# 17: Revision turn lists the valid release tags

**What broke:** 4-week backfill (2026-12-10). The Researcher invented or shortened tags (openai-agents `v1.8.2` vs real `v0.25.0`; langchain `v1.7.12` vs `langchain-anthropic==1.7.12`). The guard rejected them with `release tag not in window`, the revision turn repeated only that reason, the retry guessed again, and whole branches ended with no Claims.

Spec: Interfaces > submit_claims, revision-round bullet (sentence added 2026-12-10).

**Blocked by:** none.

**Status:** ready-for-agent

- [ ] `revision_turn` (`agents.py`) also takes the branch's Releases. When at least one rejected Claim has `last_reason == TAG_NOT_IN_WINDOW`, the turn's content gains one block listing each Release's tag and title (all of them, in the order given).
- [ ] With no tag rejection in the round, the turn's content is byte-for-byte what it is now.
- [ ] Discovery branches pass no Releases; their revision turn is unchanged.
- [ ] Caller in `graph.py` passes the branch's Releases from state.
- [ ] Do not change `TAG_NOT_IN_WINDOW`, `guard_reason`, or what is stored as `last_reason` / rendered in the Report.
- [ ] Tests (no network): tag rejection → every tag and title appears in the turn; only evidence/critic rejections → content unchanged; Discovery → unchanged. Existing tests stay green.

**Watcher step (outside the checklist):** none required. Replay keys are `branch|role|n`, so committed fixtures still replay; they just predate the new wording.

## Contract
- `research_agent.agents.revision_turn(rejected: list[ClaimRecord], releases: Sequence[Release] = ()) -> dict`, returning `{"role": "user", "content": str}`.
- `ClaimRecord` from `research_agent.claims`; `Release` from `research_agent.ports` (`tag`, `name` = title).
- End-to-end: `run_watch` with fake LLM/Web where the first draft cites a tag not in the window; the Researcher's second call receives a user message containing every Release tag and title.

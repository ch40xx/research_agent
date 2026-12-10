# 14: Guard accepts a Release's title as its tag (bug)

**What broke:** the first live recording run (`make record-fixture`, week ending 2026-12-06) dropped all three Claims about `langchain-ai/langgraph` 1.2.25 with "release tag not in window", so the Release showed as Uncovered. The tag is `1.2.25`; GitHub's release title is `langgraph==1.2.25`. The Researcher fetched the release page, saw the title and put `langgraph==1.2.25` in `release_tag`. The guard (`guard.py`, `by_tag` lookup) matches tags exactly. `cli==0.4.45` only passed because its title equals its tag.

Spec: Graph > Guard (title sentence added 2026-12-10).

**Blocked by:** none.

**Status:** ready-for-agent

- [ ] `Release` (`ports.py`) gets `name: str`, filled from GitHub's release `name` (`raw["name"] or ""`, it can be null). Give it a default of `""` so recordings and fakes that lack it still load.
- [ ] The guard accepts a Seed Claim whose `release_tag` equals a Release's tag, or else a Release's non-empty `name`.
  - An exact tag match wins over a title match.
  - A title shared by two Releases in the window matches neither (stays "release tag not in window").
- [ ] A Claim accepted by title is stored with the Release's real tag, so the report groups it under that tag and coverage counts the Release. Do this where the graph builds the ClaimRecord, not by changing the reason strings.
- [ ] Evidence for a title-matched Claim sourced from the release page is checked against that Release's body, same as a tag match.
- [ ] Tests: the exact failing case (tag `1.2.25`, title `langgraph==1.2.25`, Claim says `langgraph==1.2.25`): passes the guard, stored as `1.2.25`, Release not Uncovered. Plus: tag match beats title match; ambiguous title is rejected; empty title never matches.
- [ ] No prompt change (fix is deterministic, in code).

**Watcher step (outside the checklist):** re-run `make record-fixture`; the current `tests/fixtures/replay/thin/` (uncommitted) was recorded before this fix and lacks the new Critic calls.

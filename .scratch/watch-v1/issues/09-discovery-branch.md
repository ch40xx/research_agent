# 09: Discovery branch

**What to build:** One extra branch searches the Topic at large, so the Watcher hears about projects and announcements the Seeds don't cover. Its Claims go through the same guard, Critic and revise loop, and land in a "Found this week" section. It skips the tracked Seeds, and it doesn't check when a page was published. Spec: Graph > Discovery, Budget, Report; Interfaces > Claims checks and drafts, Report layout. Stories 13–14. ADR-0009.

**Blocked by:** 04, 06, 08.

**Status:** ready-for-agent

- [ ] A `discovery` branch runs alongside the Seed branches. It has fetch and search only, and stays inside its `split_budget` share.
- [ ] Skipping the Seeds:
  - its prompt gets the Seed list and is told to skip those projects;
  - code filters out any Discovery Claim whose Source URL starts with `https://github.com/<owner>/<repo>` (ignoring case), followed by `/` or the end of the URL;
  - a filtered Claim gets status `filtered`, isn't listed under Dropped, and is counted in the log.
- [ ] Discovery Claims have `release_tag = null`. The guard's tag check doesn't apply to them, and they don't count toward coverage.
- [ ] Supported Claims appear in "Found this week", after the Seed sections. An empty section says "Nothing found." Discovery Claims can be picked as Highlights.
- [ ] A failed Discovery branch gets the Failed line `discovery: <error kind>`.
- [ ] Seam 1 tests:
  - Discovery fills "Found this week";
  - a `github.com/crewaiinc/crewai/...` URL is filtered for the Seed `crewAIInc/crewAI`;
  - a `github.com/langchain-ai/langchain-community` URL is not filtered for the Seed `langchain-ai/langchain`;
  - a failed Discovery branch produces its Failed line;
  - an empty section says "Nothing found."

## Contract
- Same CLI and `run_watch` as 02a.
- Observable:
  - "Found this week" comes after the Seed sections;
  - no Claim whose Source URL is in a Seed's repo (by the rule above) appears in it;
  - `RunResult.claims` shows `filtered` for those Claims.

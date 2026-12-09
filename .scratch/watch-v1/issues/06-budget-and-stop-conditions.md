# 06: Budget and stop conditions

**What to build:** A run stays inside a budget the Watcher sets. When a branch reaches its share, it stops gathering, and the Report is still written. Claims already drafted still get their Critic checks and revisions, and the footer says which budget was hit. Spec: Budget; Interfaces > Watch file. Stories 26–28. ADR-0008, ADR-0013.

**Blocked by:** 03, 04, 05.

**Status:** ready-for-agent

- [ ] The Watch's `[budget]`, parsed since 02a, is now enforced. Its defaults:
  - 10 searches;
  - 30 fetches;
  - `researcher_tokens` 200000, a `shortcut:` placeholder until the first live run with fetch;
  - 2 revisions;
  - Discovery: 3 searches and 8 fetches.
- [ ] `split_budget(budget, seeds_with_releases) -> {branch: Share(searches, fetches, tokens)}`:
  - Discovery's share is reserved first and returned as `discovery`, even before ticket 09 builds that branch;
  - the remaining searches and fetches are split evenly across the Seeds with Releases, rounded down, and leftover units go one each to Seeds in Watch-file order;
  - tokens are split evenly across all branches, including `discovery`;
  - a Seed with no Releases, or with a failed Releases fetch, gets no share.
- [ ] The tokens counted are the Researcher's input plus output tokens. The cap is checked before each Researcher call, so a branch goes over by at most one call.
- [ ] Every fetch and search attempt counts, including failed and refused ones. Fetching Releases doesn't count.
- [ ] When a branch reaches any share:
  - its next tool call returns "budget reached: submit your Claims now";
  - it can't fetch or search again;
  - its drafted Claims still get Critic checks and revisions, at most 2 each;
  - revision calls after the hit are allowed and counted, so the cap is soft for revisions.
- [ ] Reaching the revision limit drops the Claim. It is not a Budget hit.
- [ ] Footer:
  - "Budget hit" lines: `<branch>: <searches|fetches|researcher_tokens>`;
  - Cost lines per role, with tokens and estimated cost ("n/a" when no price is known).
- [ ] Remove ticket 04's temporary 20-tool-call cap; the budget replaces it.
- [ ] Direct tests for `split_budget`:
  - rounding;
  - leftover units in Watch-file order;
  - a Seed with no branch;
  - the `discovery` entry.
- [ ] Seam 1 test: a budget hit still writes the Report. The footer names the branch, the limit and the uncovered Releases. After the "budget reached" tool error, the Researcher submitted its Claims.

## Contract
- TOML keys: Interfaces > Watch file.
- `split_budget(budget, seeds_with_releases) -> {branch: Share}`, including `discovery`. It is a pure function.
- Footer `Budget hit` and `Cost` lines as above.
- `RunResult` exposes `budget_hits` and `usage`.

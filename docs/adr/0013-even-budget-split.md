# The run budget is split evenly across branches before they start

Discovery takes its share of searches and fetches first (default 3 searches, 8 fetches). The rest is split evenly, rounded down, across the Seeds that have Releases in the window. Leftover units go one each to Seeds in Watch-file order. A Seed with no Releases gets no branch. Fetching Releases is plain code and doesn't count. The token cap counts Researcher tokens only and is split evenly across all branches, Discovery included. Critic and Highlights calls are bounded by the number of Claims instead, so the Critic can always check what was drafted (ADR-0008). When a branch hits any share, it stops gathering. Its drafted Claims still get their Critic checks and their revisions (at most 2 each), but those revisions can't fetch or search. Every external call has a timeout.

Each branch knows its whole budget when it starts and never coordinates with the others while running. The same inputs therefore always produce the same budget hits, and tests that use scripted fakes stay deterministic.

## Considered Options
- A shared leftover pool, where finished branches give unused budget to branches that ran out: rejected for v1. Which branch gets the extra depends on which branch finishes first, so the same week can come out differently, and budget tests become flaky. This is the upgrade path once Report footers show some Seeds hitting their cap while others finish well under it.
- A split in proportion to each Seed's Release count: deferred until footers show busy Seeds running short. It needs a cap per Seed for repos that publish many small releases.
- A budget set per Seed in the Watch file: rejected. It removes the remainder rule but replaces ADR-0008's run-level defaults with one setting per Seed.
- A single token cap covering every call: rejected. Hitting it would either leave drafted Claims unchecked or break the promise that the Critic checks them.

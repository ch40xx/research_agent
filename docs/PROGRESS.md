# Progress

## Current milestone
Watch v1 — `/cycle` on branch `cycle/watch-v1`. Live status: `.cycle/STATUS.md`.

## Milestones
<!-- Filled in during kickoff from docs/ROADMAP.md -->

## Done

## Next

## Open questions / pending decisions
- ~~Build process for Watch v1~~: resolved on 2026-12-09. `CLAUDE.md` "How we work" now describes master/worker through `/cycle`, with Claude explaining new concepts before it sends out a ticket that uses them.
- Watch v1 handoff (2026-12-09): 02a green (60 unit + 33 bb tests). Commits `8abe533`, `b60f69d`. 02a Contract now pins module paths. Next: send 02b after the user says OK. The 02b explain-before-introduce notes have been given (Send fan-out, reducers, subgraph as a node, recursion_limit). The brief starts with `/ponytail full`.
- Record/replay library check: done. No library: VCR.py works at the HTTP level and stores requests, which conflicts with ADR-0014.
- Open before 02b: malformed tool-call JSON raises `JSONDecodeError` out of `chat()`. Proposal: treat it like a reply with no tool call (one reminder, then end drafting). The user must confirm.
- Open: should `reports/` be gitignored? (02a builder flag)
- Open before 13: the user picks the hosted eval model (D10).

## Comfortable with
Python, PyTorch, Hugging Face, git, Docker basics, Linux/shell

## Introduced, not yet solid

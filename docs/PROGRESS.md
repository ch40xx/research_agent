# Progress

## Current milestone
Watch v1 — `/cycle` on branch `cycle/watch-v1`. Live status: `.cycle/STATUS.md`.

## Milestones
<!-- Filled in during kickoff from docs/ROADMAP.md -->

## Done

## Next

## Open questions / pending decisions
- ~~Build process for Watch v1~~: resolved on 2026-12-09. `CLAUDE.md` "How we work" now describes master/worker through `/cycle`, with Claude explaining new concepts before it sends out a ticket that uses them.
- Watch v1 handoff (2026-12-09): ticket 01 is green (35 tests). Commits `94f4bf0`, `2555c16`, `dad7af6`. The 02a explain-before-introduce notes have been given (Protocol, fakes vs mocks, `extra="forbid"` + `model_validator`, `tomllib`, `httpx.MockTransport`, the LLM port over two clients). Next: send 02a after the user says OK. The brief starts with `/ponytail full` and must say that the port sets `ChatResult.parsed` when a `schema` is given.
- Record/replay library check: done. No library: VCR.py works at the HTTP level and stores requests, which conflicts with ADR-0014.
- Open before 02b: malformed tool-call JSON raises `JSONDecodeError` out of `chat()`. Proposal: treat it like a reply with no tool call (one reminder, then end drafting). The user must confirm.
- Open before 13: the user picks the hosted eval model (D10).

## Comfortable with
Python, PyTorch, Hugging Face, git, Docker basics, Linux/shell

## Introduced, not yet solid

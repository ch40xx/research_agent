# Progress

## Current milestone
Watch v1 — `/cycle` on branch `cycle/watch-v1`. Live status: `.cycle/STATUS.md`.

## Milestones
<!-- Filled in during kickoff from docs/ROADMAP.md -->

## Done

## Next

## Open questions / pending decisions
- ~~Build process for Watch v1~~: resolved on 2026-12-09. `CLAUDE.md` "How we work" now describes master/worker through `/cycle`, with Claude explaining new concepts before it sends out a ticket that uses them.
- Watch v1 handoff (2026-12-09): 02b green after 1 fix round (161 tests, 1 xfail owned by ticket 05; smoke on langgraph: `guard_rejected=0 of 8`, no context warning). Commits `1fc982e`, `bf3cf57`, `d4955e8`, `338ca9d`. Next: send 03 after the user says OK. The 03 explain-before-introduce notes have been given (graph cycle via conditional edge + round counter; message history in state; recursion_limit grows with rounds). The brief starts with `/ponytail full`.
- Record/replay library check: done. No library: VCR.py works at the HTTP level and stores requests, which conflicts with ADR-0014.
- ~~Malformed tool-call JSON~~: resolved on 2026-12-09. Treated like a reply with no tool call (one reminder, then end drafting). Added to ticket 02b.
- Open: should `reports/` be gitignored? (02a builder flag)
- Open: sign off two 02b choices: Critic input as json.dumps (not XML tags); guard spec-literal step order (″ → two primes).
- Watcher step (02b), done 2026-12-09: the first smoke run gave 0 Claims (Researcher reply cut off at max_tokens; Ollama drops a truncated tool call). Fixed in `338ca9d`. Re-run: `guard_rejected=0 of 8`; the context warning did not fire (~3.8k input on an 8192 server). `.env` CONTEXT_LENGTH is 4096 and must be set to 8192.
- Open: sign off the ≤8 Claims per Seed prompt cap (from the 02b fix). It limits Release coverage; revisit in ticket 06.
- Open before 13: the user picks the hosted eval model (D10).

## Comfortable with
Python, PyTorch, Hugging Face, git, Docker basics, Linux/shell

## Introduced, not yet solid

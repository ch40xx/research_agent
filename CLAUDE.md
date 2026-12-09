# CLAUDE.md

## Project
<!-- Filled in during kickoff: 3–5 lines on the problem, the users, and what counts as done. -->

Plan: `private/ROADMAP.md` (gitignored). When planning, read only the Project 2 section unless I ask for more.
Current state: @docs/PROGRESS.md

## How we work
I'm learning LangGraph and agent engineering through this project. I need to be able to explain every part of it in an interview.

- **Pipeline:** grill → `/to-spec` → `/egm:egm-review` → `/to-tickets` → `/cycle`. Claude plans, writes briefs, sends each ticket to a subagent builder, and triages the results. Claude doesn't write feature code.
- **One feature at a time.** Don't start `/cycle` or the next feature without my OK.
- **Explain before you introduce.** Before sending out a ticket that brings in something not listed under "Comfortable with" in PROGRESS.md, explain it to me in 10 lines or fewer with a minimal example.
- **`# TODO(me)` blocks are mine.** Builders leave them alone. Give me hints, not code.
- **When I ask for a review, review.** Don't rewrite unless I ask you to.
- One ticket per slice. Keep diffs small.
- Each feature is its own branch (`cycle/<feature>`) off `main`. Claude commits and pushes there, opens a PR, and tells me "PR opened, check and merge". Only I merge. Claude never merges into, commits to or pushes to `main`.
- **Ponytail (full) for every builder.** Make the smallest complete change: reuse before writing, no speculative options or abstractions, and mark known limits with `shortcut: <limit>, <when to upgrade>`. Never cut validation at trust boundaries, security, or error handling that prevents data loss.
- `README.md` is the public front page for interviewers. Keep it accurate as features land.
- At the end of a milestone: update PROGRESS.md, add an ADR in `docs/adr/` for any design decision, and add a short note to `docs/learnings/` covering what was new and what broke.

## Engineering rules
- Python 3.12, `uv`, `ruff`, `pytest`, type hints, `pydantic` for schemas.
- Use deterministic code for predictable steps. Use the LLM only for ambiguous judgment calls, and justify each LLM call site.
- All model calls go through `src/research_agent/llm/client.py`, an OpenAI-compatible client. It logs model, input/output tokens, latency and estimated cost for every call. Default is local Ollama (`http://localhost:11434/v1`); hosted models are selected by env var.
- Every graph has explicit stop conditions and a max-step limit.
- Tools with side effects need human approval and idempotency keys.
- Unit tests make no network calls; LLM responses are mocked or recorded. Evals live in `evals/` and run with `make eval`.
- No new dependency without a one-line reason.
- Secrets only in `.env`, which is git-ignored. Never hardcode keys.
- **Never write a performance, cost or accuracy number in README or docs unless it comes from `evals/results/`.**

## Context hygiene
- Don't explore the whole repo. Search, then read the specific files you need.
- Run tests through the `test-runner` subagent so only failures come back.
- Summarise long logs; don't paste them.
- Before I `/clear`, write the handoff into PROGRESS.md: what changed, what's next, and any open questions.

## Commands
<!-- Filled in during Milestone 0 -->
- Check (lint + format + tests, used by `/cycle`): `uv run ruff check . && uv run ruff format --check . && uv run pytest -q`
- `uv run pytest -q`
- `uv run ruff check . && uv run ruff format --check .`
- `make eval`
- `docker compose up`

## Agent skills

### Issue tracker

Local markdown under `.scratch/<feature>/` (spec.md + issues/NN-*.md). See `docs/agents/issue-tracker.md`.

### Triage labels

Default five roles, recorded as a `Status:` line in each ticket. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` at root + `docs/adr/`. See `docs/agents/domain.md`.

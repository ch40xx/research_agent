# 03: The Claim's own Release version counts as stated

**What to build:** a Seed Claim whose only "missing" number is the version in the tag or title of the Release the guard matched, with Evidence found in that Release's notes, passes the number check and goes to the Critic. The Critic eval applies the same allowance using two new optional labelled-row fields. Spec: `.scratch/number-pre-check/spec.md`, section "Addendum". Decision: ADR-0023.

**Blocked by:** 01, 02 (done)

**Status:** ready-for-agent

- [ ] The number rule accepts the matched Release's tag and title (e.g. an optional third argument); their numbers count as stated. Called with nothing, it behaves exactly as now.
- [ ] The graph's guard step passes the matched Release's tag and title only for a Seed Claim whose Source is one of the branch's Release pages (the case where the Evidence was checked against the matched Release's notes). Discovery Claims and Claims sourced from other fetched pages get nothing.
- [ ] Tests: `Release 1.3.0 ...` under tag `langgraph==1.3.0` with changelog Evidence passes; a version of another Release in the window still fails; an invented tag is still rejected as tag not in window; another missing number (`>=5.17.0`) still fails with only that number in the reason; a Discovery Claim gets no allowance; a Claim sourced from a non-Release page gets no allowance.
- [ ] Labelled rows (`labels.Row`) gain optional `release_tag: str | None` and `from_release_notes: bool = False`; reading an existing file without them still works; `labels export` fills them from the store (title alongside the tag where the export has it).
- [ ] The Critic eval passes a row's `release_tag` to the rule only when `from_release_notes` is true; `pre_check` counts reflect the allowance. Tests with a fake LLM.
- [ ] Do not edit `evals/labelled.jsonl` or any file under `evals/` (Claude backfills and relabels the data).
- [ ] Check passes: `uv run ruff check . && uv run ruff format --check . && uv run pytest -q`.

## Contract
- `research_agent.guard.missing_numbers(claim, evidence, <release tag/title>)` → missing numbers.
- Graph: as ticket 01's contract; observe status, reason, Critic calls.
- Eval: as ticket 02's contract, with labelled rows carrying `release_tag` / `from_release_notes`.

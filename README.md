# <Project name>

<!-- Public front page. Claude Code drafts it during the project; finalize at the last milestone.
Sections to end up with: what it does, architecture diagram, how to run it, eval results (from evals/results/ only), design decisions (link docs/adr/), limitations. -->

## Run

```sh
cp .env.example .env            # optional: GITHUB_TOKEN raises GitHub's rate limit
uv run --env-file .env research-agent run watches/agent-frameworks.toml [--end-date YYYY-MM-DD]
```

Writes `reports/<watch name>/<end date>.md`. Each run is also stored in SQLite (`RESEARCH_AGENT_DB`, default `data/research_agent.sqlite`). Re-running the same Watch and end date replaces that run. A run that writes no Report keeps the old Report and rows and exits non-zero. The end date defaults to yesterday (UTC). Watch file format: `.scratch/watch-v1/spec.md` > Interfaces > Watch file.

For each Seed with Releases in the window, a Researcher drafts Claims from the Release notes, code checks each Claim's Evidence against those notes, and a Critic rules on the Claims that pass. The Report lists only the Claims the Critic ruled supported, under their Release tags. The run logs one `guard_rejected=<k> of <n>` line per Seed to stderr.

A Seed whose Releases can't be fetched gets no branch, and a branch whose Researcher's model call fails keeps the Claims it already had supported. Both are named under `### Failed` in the footer, and the other Seeds still report. If every Seed failed, no Report is written and the exit code is 1. The footer also lists each Release that no supported Claim names (`### Uncovered Releases`).

The Watch's `[budget]` is split across branches before they start (ADR-0013). A branch that asks for a fetch or search past its share gets "budget reached: submit your Claims now" and stops gathering. Its drafted Claims still get Critic checks and revisions, and the footer names the branch and the limit under `### Budget hit`. A Claim dropped after its last revision is not a budget hit.

A Discovery branch runs beside the Seed branches: it searches the Topic at large, is told which Seeds to skip, and code filters out any Claim whose Source URL is inside a Seed's repo (`filtered=<k>` in the log, not listed under Dropped). Its supported Claims go under "Found this week". It doesn't check when a page was published. If it fails, the footer says `discovery: <error kind>`; if every Seed and Discovery failed, no Report is written.

Branches run in parallel in the graph, but model calls queue in the client behind one semaphore (`LLM_MAX_CONCURRENCY`, default 1). Ollama itself defaults `OLLAMA_NUM_PARALLEL` to 1 (Ollama docs, checked 2026-12-09), so raising the client limit only helps once the server's is raised too.

### Labelled set

`research-agent export --watch NAME --out FILE`, then `research-agent labels split FILE`, `labels audit FILE --out AUDIT` and `labels agree FILE AUDIT` build and check the Critic eval's labelled set. The steps, including the two outside-the-CLI subagent steps, are in `evals/README.md`.

### Local Ollama

Both roles default to `qwen3.5:9b` on `http://localhost:11434/v1` (see `.env.example`).

**Required:** set `OLLAMA_CONTEXT_LENGTH` on the Ollama server and `RESEARCHER_CONTEXT_LENGTH` and `CRITIC_CONTEXT_LENGTH` in `.env` to the same value, large enough for several fetched pages. The client warns (`llm_context_full`) when a prompt reaches `<ROLE>_CONTEXT_LENGTH`, so that value must match the server's.

```sh
OLLAMA_CONTEXT_LENGTH=16384 ollama serve
make smoke   # runs one real Seed through the CLI; needs Ollama and network
```

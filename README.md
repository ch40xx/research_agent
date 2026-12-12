# <Project name>

<!-- Public front page. Claude Code drafts it during the project; finalize at the last milestone.
Sections to end up with: what it does, architecture diagram, how to run it, eval results (from evals/results/ only), design decisions (link docs/adr/), limitations. -->

## Run

```sh
cp .env.example .env            # TAVILY_API_KEY for web search; GITHUB_TOKEN (optional) raises GitHub's rate limit
uv run --env-file .env research-agent run watches/agent-frameworks.toml [--end-date YYYY-MM-DD]
```

Writes `reports/<watch name>/<end date>.md`. Each run is also stored in SQLite (`RESEARCH_AGENT_DB`, default `data/research_agent.sqlite`). Re-running the same Watch and end date replaces that run. A run that writes no Report keeps the old Report and rows and exits non-zero. The end date defaults to yesterday (UTC). Watch file format: `.scratch/watch-v1/spec.md` > Interfaces > Watch file.

Weekly from cron (paths are relative to the repo, so `cd` first):

```sh
0 6 * * 1  cd /path/to/research_agent && uv run --env-file .env research-agent run watches/agent-frameworks.toml
```

For each Seed with Releases in the window, a Researcher drafts Claims from the Release notes, code checks each Claim's Evidence against those notes and that its Release is in the window (by tag, or by its GitHub title, stored under the tag), and a Critic rules on the Claims that pass. The Report lists only the Claims the Critic ruled supported, under their Release tags. The run logs one `guard_rejected=<k> of <n>` line per Seed to stderr.

A Seed whose Releases can't be fetched gets no branch, and a branch whose Researcher's model call fails keeps the Claims it already had supported. Both are named under `### Failed` in the footer, and the other Seeds still report. If every Seed failed, no Report is written and the exit code is 1. The footer also lists each Release that no supported Claim names (`### Uncovered Releases`).

The Watch's `[budget]` is split across branches before they start (ADR-0013). A branch that asks for a fetch or search past its share gets "budget reached: submit your Claims now" and stops gathering. Its drafted Claims still get Critic checks and revisions, and the footer names the branch and the limit under `### Budget hit`. A Claim dropped after its last revision is not a budget hit.

A Discovery branch runs beside the Seed branches: it searches the Topic at large, is told which Seeds to skip, and code filters out any Claim whose Source URL is inside a Seed's repo (`filtered=<k>` in the log, not listed under Dropped). Its supported Claims go under "Found this week". It doesn't check when a page was published. If it fails, the footer says `discovery: <error kind>`; if every Seed and Discovery failed, no Report is written.

Branches run in parallel in the graph, but model calls queue in the client behind one semaphore (`LLM_MAX_CONCURRENCY`, default 1). Ollama itself defaults `OLLAMA_NUM_PARALLEL` to 1 (Ollama docs, checked 2026-12-09), so raising the client limit only helps once the server's is raised too.

### Record and replay

`run --record DIR` saves every model and web response to `DIR/llm.json` and `DIR/web.json` (responses only, never requests or keys). `run --replay DIR` serves them back, so the run needs no Ollama, network or keys and gives the same Report every time. A call with no recording stops the whole run with `error: ...` and exit 1, so a stale recording can't pass as a smaller Report. Replay serves the old model output after a prompt edit, so prompt quality is judged by evals and live runs, not replay (ADR-0014).

`make record-fixture` re-records `tests/fixtures/replay/thin/`, which the offline end-to-end test replays.

### Reading results over MCP

`research-agent mcp` serves the store read-only over stdio, with three tools: `list_watches`, `get_report` (latest or by end date) and `search_claims` (supported Claims that reached a Report, with Evidence and Source URL). There is no tool to start a run or write. Example client entry:

```json
{"command": "uv", "args": ["run", "--directory", "/path/to/research_agent", "research-agent", "mcp"]}
```

### Labelled set

`research-agent export --watch NAME --out FILE`, then `research-agent labels split FILE`, `labels audit FILE --out AUDIT [--split dev|holdout]` and `labels agree FILE AUDIT` build and check the Critic eval's labelled set. The steps, including the two outside-the-CLI subagent steps, are in `evals/README.md`.

### Evals

- `research-agent eval critic --set FILE --split dev|holdout --models M1,M2` measures, per Critic model, the false-accept rate (Claims labelled not supported that the Critic passed) first and the false-reject rate second, each with its counts. A reply the Critic can't parse counts as wrong in both. A model written `provider:name` reads `<PROVIDER>_BASE_URL` and `<PROVIDER>_API_KEY`. A stopped live run resumes where it left off.
- `research-agent eval recall --watch NAME` collects Release coverage from every stored run of that Watch.
- `make eval` runs the Critic eval on the holdout split of `evals/labelled.jsonl` with `EVAL_MODELS` (`qwen3.5:9b`, `gemma4:12b`, `openrouter:meta/muse-ember-1.1:free`).
- Every eval writes a results file to `evals/results/`. Without a passed audit (`audit_result.json`) the file has `headline: null` and says why.

#### Results (baseline, 2026-12-10)

From `evals/results/critic-holdout-20261210T143358Z.json`: the 107-row holdout (78 not supported, 29 supported) of a 158-row labelled set. The set is 108 real Researcher drafts from 4 backfilled weeks plus 50 deliberately broken copies (wrong version, swapped feature, overstated scope), labelled blind by a separate model.

| Critic model | False accept | False reject | Parse failures |
|---|---|---|---|
| `qwen3.5:9b` (local, the run default) | 43 / 78 (55%) | 0 / 29 (0%) | 0 |
| `gemma4:12b` (local) | 35 / 78 (45%) | 0 / 29 (0%) | 0 |
| `meta/muse-ember-1.1:free` (OpenRouter) | 6 / 78 (8%) | 4 / 29 (14%) | 6 |

- The local Critics pass about half of the Claims the labels call not supported. The labels count "partly supported" (the Claim adds a version, a reason or a scope word the Evidence doesn't state) as not supported.
- The hosted model reasons before answering; 6 replies hit the 2048-token cap with no verdict and count as wrong in both rates.

**Label check.** I audited the labels twice, blind, on 30 fresh rows each time: 22 of 30 agreement both times, against a bar of 27. Most disagreements were my own misses under the agreed rules, including broken Claims I passed; I reviewed each one and kept the model's label. Because the bar wasn't met, the results file publishes no headline number, by design (ADR-0005). Both audits and every disagreement are in `evals/`.

**Release coverage.** From `evals/results/recall-agent-frameworks-20261210T143412Z.json`: 32 of 77 Releases (42%) got at least one supported Claim across the 4 weeks (44%, 26%, 71%, 50%). `langchain-ai/langchain` ships many package Releases a week, and most of its Releases go uncovered in the Reports.

**Detail Critic (rejected).** A Critic that marks each Detail of a Claim, with code deriving the Verdict (ADR-0019), cut false accepts on this holdout to 10 / 78 but raised false rejects to 6 / 29, missing its 3 / 29 bar (`evals/results/critic-holdout-20261211T120834Z.json`), so it was not merged; the same audit caveat applies.

### Known limits

- The Researcher sometimes invents or shortens a release tag (`v1.8.2` for `v0.25.0`). The guard rejects those Claims, and the revision message then lists every valid tag and title for the branch. Whether this stops branches from dropping hasn't been measured yet: the recall numbers above predate it.
- Backfilled runs search today's web, so Discovery returns the same Claims for every past week.
- Discovery can write about a Seed project when the source is a third-party blog; only Seed-repo URLs are filtered.

### Local Ollama

Both roles default to `qwen3.5:9b` on `http://localhost:11434/v1` (see `.env.example`).

**Required:** set `OLLAMA_CONTEXT_LENGTH` on the Ollama server and `RESEARCHER_CONTEXT_LENGTH` and `CRITIC_CONTEXT_LENGTH` in `.env` to the same value, large enough for several fetched pages. The client warns (`llm_context_full`) when a prompt reaches `<ROLE>_CONTEXT_LENGTH`, so that value must match the server's.

```sh
OLLAMA_CONTEXT_LENGTH=16384 ollama serve
make smoke   # runs one real Seed through the CLI; needs Ollama and network
```

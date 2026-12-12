# Research agent with cross-checking

A weekly Watch over an ecosystem (here: agent frameworks). For each tracked project, a Researcher agent drafts Claims from its Release notes, code checks each Claim against the quoted Evidence, and a separate Critic agent rules on what passes. The Report cites only the Claims that survive. Runs on a local model by default; every model call is logged with tokens, latency and cost. The Critic has its own labelled eval with a blind-label audit.

```mermaid
flowchart LR
  W[Watch file] --> F{fan-out}
  F --> S1[Seed branch] & S2[Seed branch] & D[Discovery branch]
  S1 --> R[Researcher] --> G[guard: Evidence in Source, tag in window, numbers in Evidence] --> C[Critic]
  C -- rejected --> R
  G -- rejected --> R
  C --> M[merge: Highlights + Report] --> DB[(SQLite)] --> MCP[read-only MCP]
```

Design decisions are in `docs/adr/` (0001-0022); terms are in `GLOSSARY.md`.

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

For each Seed with Releases in the window, a Researcher drafts Claims from the Release notes, code checks each Claim's Evidence against those notes, that its Release is in the window (by tag, or by its GitHub title, stored under the tag), and that every number written in digits in the Claim appears in its Evidence (ADR-0022), and a Critic rules on the Claims that pass. A Claim that fails a check goes back to the Researcher with the reason, for at most 2 revision rounds. The Report lists only the Claims the Critic ruled supported, under their Release tags. The run logs one `guard_rejected=<k> of <n>` line per Seed to stderr.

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

#### Results (baseline, 2026-12-12)

From `evals/results/critic-holdout-20261212T100139Z.json`: the 190-row holdout (147 not supported, 43 supported) of a 352-row labelled set. The holdout is 194 real Researcher first Drafts from 9 backfilled weeks (2026-09-16 to 2026-11-11), Discovery excluded, minus the 4 rows moved to dev after the failed third audit. Nobody designing the Critic has read them. The 162 dev rows are the earlier 158-row set (including its 50 broken copies) plus those 4. Every row is labelled blind under one written rubric (`evals/LABELLING.md`); 56 holdout labels are mine from the audits, the rest are the labelling model's.

| Critic model | False accept | False reject | Parse failures |
|---|---|---|---|
| `qwen3.5:9b` (local, the run default) | 129 / 147 (88%) | 0 / 43 (0%) | 0 |
| `gemma4:12b` (local) | 124 / 147 (84%) | 0 / 43 (0%) | 0 |
| `meta/muse-ember-1.1:free` (OpenRouter) | 16 / 147 (11%) | 1 / 43 (2%) | 7 |

- The labels count "partly supported" as not supported. Under the rubric a Detail the Evidence doesn't state (a version, a reason, a scope word) makes a Claim partly supported, and the local Critics pass most of those.
- The hosted model reasons before answering; 7 replies hit the 2048-token cap with no verdict and count as wrong in both rates.
- The results file marks the tree dirty: the run was resumed after Ollama was OOM-killed, and the only dirty files are the eval's own checkpoints. The set is pinned by the recorded commit.
- Earlier baseline, on the old holdout (now dev) under the old one-line labelling rule: `evals/results/critic-holdout-20261210T143358Z.json`. Its rates aren't comparable with these.

#### Number pre-check (2026-12-12)

From `evals/results/critic-holdout-20261212T123618Z.json`: the same 190-row holdout, with the guard's number check run before the Critic (a row that fails it is scored unsupported with no model call). The check rejected 113 rows, none of them labelled supported. The ship bar, set before the run, was false accept ≤ 64 / 147 and false reject ≤ 3 / 43 for `qwen3.5:9b`; it passed, so the check is merged (ADR-0022).

| Critic model | False accept | False reject | Parse failures |
|---|---|---|---|
| `qwen3.5:9b` (local, the run default) | 26 / 147 (18%) | 0 / 43 (0%) | 0 |
| `gemma4:12b` (local) | 22 / 147 (15%) | 0 / 43 (0%) | 0 |
| `meta/muse-ember-1.1:free` (OpenRouter) | 12 / 147 (8%) | 1 / 43 (2%) | 5 |

**What it costs in a live run.** From `evals/results/live-week-agent-frameworks-2026-12-09.json` (one rerun of one week, against that week's stored run without the check): Seed Claims supported went from 19 to 7, with 11 withdrawn; the guard's number check rejected 15 Drafts; Uncovered Releases went from 9 to 14; Researcher calls from 14 to 15. The Researcher keeps naming the Release's version in its revisions, so most rejected Claims never pass. The rerun also had no Highlights (its selection call returned an invalid pick, with 12 supported Claims available).

**Own Release version allowance (rejected).** All 15 number rejections in that live rerun were the Claim naming its own Release's version, which the guard already verifies against GitHub. Letting that version count as stated (ADR-0023), with the rubric amended and the 107 affected holdout rows relabelled blind (85 by labelling subagents, 22 by me), missed its bar: `qwen3.5:9b` false accept 62 / 80 (78%, bar 43.5%), false reject 4 / 110 (`evals/results/critic-holdout-20261212T134615Z.json`). Many Claims that name their version also add a reason or scope word the Evidence doesn't state; the version check was catching those by accident, and the local Critic passes them. The change was reverted (tag `own-release-version-miss`).

**Label check.** Passed on the second try. The first two audits (on the old set) agreed with the model labels on 22 of 30 each (`evals/audit-1_result.json`, `evals/audit-2_result.json`), against a bar of 27, so I wrote a shared rubric with worked examples and calibrated it on 20 dev rows first (15 of 20, `evals/calibration.jsonl`). The third audit, on the fresh holdout, agreed on 26 of 30 (`evals/audit-3_result.json`). Its 4 disagreements were opened, those rows moved to dev, and the rubric gained them as examples with no rule change. The re-audit, on 30 fresh holdout rows, agreed on 29 of 30 (`evals/audit_result.json`; the results file's `headline` is set only because it passed), and its disagreement was left unopened (ADR-0005, ADR-0020). All audits are in `evals/`.

**Release coverage.** From `evals/results/recall-agent-frameworks-20261210T143412Z.json`: 32 of 77 Releases (42%) got at least one supported Claim across the 4 weeks (44%, 26%, 71%, 50%). `langchain-ai/langchain` ships many package Releases a week, and most of its Releases go uncovered in the Reports.

**Detail Critic (rejected).** A Critic that marks each Detail of a Claim, with code deriving the Verdict (ADR-0019), cut false accepts on the old holdout (now dev) to 10 / 78 but raised false rejects to 6 / 29, missing its 3 / 29 bar (`evals/results/critic-holdout-20261211T120834Z.json`), so it was not merged. That holdout was read for design afterwards, which is why the set above has a fresh one.

### Known limits

- The Researcher sometimes invents or shortens a release tag (`v1.8.2` for `v0.25.0`). The guard rejects those Claims, and the revision message then lists every valid tag and title for the branch. Whether this stops branches from dropping hasn't been measured yet: the recall numbers above predate it.
- The Researcher names the Release's version in most Claims, though the release notes rarely state it. The number check now rejects those, and the Researcher mostly fails to rewrite them, so live Reports are much shorter (see "What it costs in a live run"). Simply allowing the Claim's own version was tried and rejected (above): it lets through Claims whose other Details are unstated. A fix needs both a Researcher that doesn't add the version and a stricter Critic for reasons and scope words.
- The number check only sees digits. A number written in words passes unchecked, and a small number (`3`) is often "stated" by a date, PR number or prerelease suffix in the Evidence.
- The Critic still passes Claims that add a reason or a scope word the Evidence doesn't state; the number check can't see those.
- The hosted eval model is the strictest Critic measured (above), but the project runs locally by default (ADR-0011) and that model is free and rate-limited; a hosted Critic as the default is an open decision.
- Highlights selection is one model call; an invalid pick leaves a Report with no Highlights.
- `labels audit` lists sampled rows in sampling order (model-supported first); shuffle the file before labelling.
- Backfilled runs search today's web, so Discovery returns the same Claims for every past week.
- Discovery can write about a Seed project when the source is a third-party blog; only Seed-repo URLs are filtered.

### Local Ollama

Both roles default to `qwen3.5:9b` on `http://localhost:11434/v1` (see `.env.example`).

**Required:** set `OLLAMA_CONTEXT_LENGTH` on the Ollama server and `RESEARCHER_CONTEXT_LENGTH` and `CRITIC_CONTEXT_LENGTH` in `.env` to the same value, large enough for several fetched pages. The client warns (`llm_context_full`) when a prompt reaches `<ROLE>_CONTEXT_LENGTH`, so that value must match the server's.

```sh
OLLAMA_CONTEXT_LENGTH=16384 ollama serve
make smoke   # runs one real Seed through the CLI; needs Ollama and network
```

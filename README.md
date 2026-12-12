# Research agent with cross-checking

[![check](https://github.com/ch40xx/research_agent/actions/workflows/check.yml/badge.svg)](https://github.com/ch40xx/research_agent/actions/workflows/check.yml)

Point it at a few GitHub projects. Once a week it reads their new releases and writes you a short Markdown report of what changed. Each line of the report quotes the release note it came from, and is checked twice before it gets in: once by plain code, once by a second AI model acting as a critic. Anything that can't be backed by the source is left out, and listed at the bottom so you can see what was dropped and why.

It runs on your own machine with a free local model ([Ollama](https://ollama.com)) by default. You can also point it at any OpenAI-compatible hosted model.

An excerpt of a real Report (shortened):

```text
# agent-frameworks: week ending 2026-12-09

## langchain-ai/langchain
### langchain==1.5.3
- The library now raises IncompleteStreamError when a stream ends without receiving a finish signal. ([source](https://github.com/langchain-ai/langchain/releases/tag/...))
- The library now times out stalled MCP calls and returns failures to the model. ([source](...))

## Found this week
- ... news about the topic from outside the tracked projects ...

---
### Dropped
- <a claim that failed a check>: numbers not in evidence: 1.3.0 (guard)
### Uncovered Releases
- langchain-ai/langgraph 1.3.0
### Cost
- researcher: qwen3.5:9b, 41897 in / 4645 out, $0.0000
```

## Contents

- [How it works](#how-it-works)
- [Try it in two minutes (no setup)](#try-it-in-two-minutes-no-setup)
- [Run it for real](#run-it-for-real)
- [Track your own projects](#track-your-own-projects)
- [Reading a Report](#reading-a-report)
- [Run it every week](#run-it-every-week)
- [Use a hosted model instead of Ollama](#use-a-hosted-model-instead-of-ollama)
- [Ask questions about past Reports (MCP)](#ask-questions-about-past-reports-mcp)
- [Settings](#settings)
- [Troubleshooting](#troubleshooting)
- [How well does it work?](#how-well-does-it-work)
- [For developers](#for-developers)

## How it works

You describe what to track in a small file called a **Watch**: a topic and a list of GitHub repos (the **Seeds**). For one week of releases:

1. **Gather.** For each Seed, the agent fetches that week's GitHub Releases. A separate **Discovery** step searches the web for news on the topic that none of the Seeds cover.
2. **Draft.** A **Researcher** model reads the release notes (and can fetch pages or search) and writes short **Claims**. Each Claim quotes the exact passage it rests on (its **Evidence**).
3. **Check with code.** A guard checks that the quoted Evidence really appears in the source, that the release is a real one from that week, and that every number in the Claim appears in the Evidence.
4. **Check with a critic.** A second model call, the **Critic**, judges each remaining Claim against its Evidence: supported, partly supported or unsupported.
5. **Revise.** Rejected Claims go back to the Researcher with the reason, at most twice. Claims it can't fix are dropped.
6. **Report.** Only supported Claims go in the Report, plus three **Highlights** at the top and a footer of what was dropped, what failed and what it cost. Every run is also saved to a local SQLite database.

```mermaid
flowchart LR
  W[Watch file] --> F{one branch per repo}
  F --> S1[repo branch] & S2[repo branch] & D[Discovery branch]
  S1 --> R[Researcher] --> G[code guard] --> C[Critic]
  G -- rejected --> R
  C -- rejected --> R
  C --> M[Highlights + Report] --> DB[(SQLite)] --> MCP[read-only MCP server]
```

Built with [LangGraph](https://github.com/langchain-ai/langgraph). The words above (Watch, Seed, Claim, Evidence, Critic...) are defined in [GLOSSARY.md](GLOSSARY.md); the reasons behind each design choice are in [docs/adr/](docs/adr/).

## Try it in two minutes (no setup)

The repo ships a recorded run, so you can see a full Report without Ollama, API keys or network. You only need [uv](https://docs.astral.sh/uv/getting-started/installation/) (it installs the right Python for you).

```sh
git clone https://github.com/ch40xx/research_agent.git
cd research_agent
uv sync
uv run research-agent run tests/fixtures/watch.toml --end-date 2026-12-06 --replay tests/fixtures/replay/thin
cat reports/thin/2026-12-06.md
```

`--replay` serves the recorded model and web answers back instead of calling anything, so it gives the same Report every time.

## Run it for real

**You need:**

| What | Why | How |
|---|---|---|
| [uv](https://docs.astral.sh/uv/getting-started/installation/) | runs the project (Python 3.12+) | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| [Ollama](https://ollama.com/download) | the local model | install, then `ollama pull qwen3.5:9b` |
| A GPU | the 9B model; developed on a 16 GB card | a CPU works, slowly |
| [Tavily](https://tavily.com) API key (optional) | web search for the Researcher and Discovery | free tier; without it, searches fail and the run continues without them |
| GitHub token (optional) | raises GitHub's rate limit for unauthenticated requests | any token with no scopes |

**1. Start Ollama with a big enough context window.** Release notes and fetched pages are long. Use the same number here and in `.env` (step 2):

```sh
OLLAMA_CONTEXT_LENGTH=8192 ollama serve
```

**2. Configure.**

```sh
uv sync
cp .env.example .env
# edit .env: paste TAVILY_API_KEY and GITHUB_TOKEN if you have them
```

The defaults in `.env.example` already point both models at local Ollama. `.env` is git-ignored; never commit it.

**3. Run the example Watch** (six agent-framework repos, last 7 days):

```sh
uv run --env-file .env research-agent run watches/agent-frameworks.toml
```

The Report is written to `reports/agent-frameworks/<end date>.md`. Progress and one line per model call (tokens, time, cost) go to the terminal. A full run of six repos on a local 9B model takes a while; that's normal.

**Pick a week:** `--end-date 2026-11-30` reports the 7 days ending that date (default: yesterday, UTC). Re-running the same Watch and date replaces the earlier result.

## Track your own projects

Make a file like `watches/my-stack.toml`:

```toml
name = "my-stack"                 # lowercase letters, digits, hyphens; used for folder names
topic = "Python web frameworks"   # what Discovery searches the web for
seeds = [                         # GitHub repos as owner/repo; they must publish GitHub Releases
  "pallets/flask",
  "encode/starlette",
]
window_days = 7                   # optional: days per Report (default 7)

[budget]                          # optional: limits per run (defaults shown)
searches = 10                     # web searches, all branches together
fetches = 30                      # page fetches, all branches together
discovery_searches = 3            # the part of the above reserved for Discovery
discovery_fetches = 8
researcher_tokens = 200000        # Researcher token budget, split across branches
revisions = 2                     # how many times a rejected Claim can be rewritten
```

Then run it:

```sh
uv run --env-file .env research-agent run watches/my-stack.toml
```

A typo in the file stops the run with a message naming the bad field. Repos that only tag versions without publishing GitHub Releases have nothing to report.

## Reading a Report

| Section | What it is |
|---|---|
| **Highlights** | three supported Claims picked as the most important, with a short summary written only from them (left out when fewer than three Claims are supported) |
| **One heading per repo, then per release** | the supported Claims for that release, each with a link to its source |
| **Found this week** | supported Claims from Discovery (outside the tracked repos) |
| **Dropped** | Claims that failed a check, with the reason and who rejected them (`guard` = code, `critic` = the model, `withdrawn` = the Researcher gave up) |
| **Failed** | repos whose releases couldn't be fetched or whose model calls failed; the rest still report |
| **Budget hit** | branches that ran out of searches or fetches |
| **Uncovered Releases** | releases that ended up with no supported Claim |
| **Cost** | tokens per model (and dollars for hosted models with a known price) |

If every repo failed, no Report is written and the command exits with code 1; an earlier Report for that week is kept.

## Run it every week

With cron (Mondays at 06:00; `cd` first, paths are relative to the repo):

```sh
0 6 * * 1  cd /path/to/research_agent && uv run --env-file .env research-agent run watches/agent-frameworks.toml
```

Ollama has to be running when the job fires.

## Use a hosted model instead of Ollama

Any OpenAI-compatible endpoint works. Set the model, URL and key per role in `.env`; the Researcher and the Critic can use different models:

```sh
RESEARCHER_MODEL=<model name>
RESEARCHER_BASE_URL=https://openrouter.ai/api/v1
RESEARCHER_API_KEY=<your key>
CRITIC_MODEL=<model name>
CRITIC_BASE_URL=https://openrouter.ai/api/v1
CRITIC_API_KEY=<your key>
```

On the labelled test set, a hosted Critic rejected far more bad Claims than the local one (see [How well does it work?](#how-well-does-it-work)).

## Ask questions about past Reports (MCP)

Every run is stored in `data/research_agent.sqlite`. `research-agent mcp` serves it **read-only** to any MCP client (Claude Desktop, Claude Code, and others) with three tools: `list_watches`, `get_report` (latest, or for a given week) and `search_claims` (supported Claims with their Evidence and source). It can't start runs or change anything.

Add this to your MCP client's server config:

```json
{"command": "uv", "args": ["run", "--directory", "/path/to/research_agent", "research-agent", "mcp"]}
```

## Settings

All in `.env` (see `.env.example` for every option, with comments):

| Variable | Default | What it does |
|---|---|---|
| `RESEARCHER_MODEL`, `CRITIC_MODEL` | `qwen3.5:9b` | model per role |
| `RESEARCHER_BASE_URL`, `CRITIC_BASE_URL` | `http://localhost:11434/v1` | OpenAI-compatible endpoint per role |
| `RESEARCHER_API_KEY`, `CRITIC_API_KEY` | `ollama` | key per role (Ollama ignores it) |
| `RESEARCHER_CONTEXT_LENGTH`, `CRITIC_CONTEXT_LENGTH` | `8192` in `.env.example` (`4096` if unset) | must equal Ollama's `OLLAMA_CONTEXT_LENGTH`; you get a warning when a prompt fills it |
| `TAVILY_API_KEY` | empty | web search |
| `GITHUB_TOKEN` | empty | higher GitHub rate limit; sent only to api.github.com |
| `FETCH_MAX_CHARS` | `12000` | how much of a fetched page the Researcher sees |
| `LLM_MAX_CONCURRENCY` | `1` | model calls in flight at once; raise only if your server runs calls in parallel (Ollama: `OLLAMA_NUM_PARALLEL`) |
| `RESEARCH_AGENT_DB` | `data/research_agent.sqlite` | where runs are stored |

## Troubleshooting

| You see | Do this |
|---|---|
| `llm_context_full` warnings, or Claims that stop mid-sentence | raise `OLLAMA_CONTEXT_LENGTH` and both `*_CONTEXT_LENGTH` values together, to the same number |
| Connection refused on `localhost:11434` | start Ollama (`ollama serve`) and check `ollama list` shows `qwen3.5:9b` |
| Search errors in the log, few "Found this week" items | set `TAVILY_API_KEY` in `.env` and pass `--env-file .env` |
| A repo listed under **Failed** with a GitHub error | set `GITHUB_TOKEN` (rate limit), or check the repo name and that it publishes Releases |
| Ollama is killed or very slow | the model doesn't fit your GPU; close other GPU apps or use a hosted model |
| A short Report with many **Dropped** lines | expected for now: see the first item in [Known limits](#known-limits) |

## How well does it work?

The Critic is measured on a labelled set of 190 Claims the agent really wrote, labelled blind under a written rubric ([evals/LABELLING.md](evals/LABELLING.md)) and spot-checked by hand. The key number is the **false accept rate**: Claims the source doesn't fully support that still got through.

From [`evals/results/critic-holdout-20261212T123618Z.json`](evals/results/critic-holdout-20261212T123618Z.json), with the code's number check in front of the Critic:

| Critic model | Bad Claims let through | Good Claims wrongly rejected |
|---|---|---|
| `qwen3.5:9b` (local, the default) | 26 / 147 (18%) | 0 / 43 (0%) |
| `gemma4:12b` (local) | 22 / 147 (15%) | 0 / 43 (0%) |
| `meta/muse-ember-1.1:free` (hosted, OpenRouter) | 12 / 147 (8%) | 1 / 43 (2%) |

Without the number check, the local default let 129 of 147 through ([baseline](evals/results/critic-holdout-20261212T100139Z.json)). Full write-up, including two changes that were tried and rejected: [docs/results.md](docs/results.md).

### Known limits

- **Reports are short right now.** The Researcher names the release's version in most Claims, but release notes rarely repeat it, so the number check rejects those and the Researcher mostly can't rewrite them. In one live week, supported repo Claims fell from 19 to 7 ([`evals/results/live-week-agent-frameworks-2026-12-09.json`](evals/results/live-week-agent-frameworks-2026-12-09.json)). Simply allowing the version back was tried and made accuracy worse ([docs/results.md](docs/results.md)).
- The local Critic still passes Claims that add a reason or scope ("to improve performance", "for all users") that the source doesn't state.
- The number check only sees digits; a number written as a word isn't checked.
- Discovery searches today's web, so running an old week shows today's news, and it can include third-party posts about the tracked repos.
- Highlights are picked by one model call; if it returns an invalid pick, the Report has no Highlights.

More in [docs/results.md](docs/results.md#known-limits-detail).

## For developers

```sh
make test     # all tests, offline (model and web calls are recorded or faked)
make lint     # ruff check + format check
make smoke    # one real run through Ollama and the network
make eval     # Critic eval on the labelled holdout (needs Ollama models and an OpenRouter key)
```

- **Record and replay.** `run --record DIR` saves every model and web response (responses only, never requests or keys); `run --replay DIR` plays them back offline. A call with no recording stops the run, so a stale recording can't pass quietly. Replay keys are stable across prompt edits ([ADR-0014](docs/adr/0014-replay-stable-keys.md)), so prompt quality is judged by evals, not replay.
- **Evals and labels.** `research-agent export`, `labels split|audit|agree` and `eval critic|recall` build and score the labelled set; the full procedure is in [evals/README.md](evals/README.md).
- **Code map.** `src/research_agent/`: `graph.py` (the LangGraph graph: fan-out, guard, Critic, revisions), `agents.py` (prompts and model calls), `guard.py` (code checks), `highlights.py`, `report.py`, `store.py` (SQLite), `mcp_server.py`, `evals.py`, `labels.py`, `llm/client.py` (the one model client; logs tokens, latency and cost for every call).
- **How it was built.** Each feature has a spec, a review and tickets in [`.scratch/`](.scratch/), was built slice by slice with black-box tests (`tests/blackbox/`), and records its design decisions in [docs/adr/](docs/adr/) and what went wrong in [docs/learnings/](docs/learnings/). Progress log: [docs/PROGRESS.md](docs/PROGRESS.md).

## License

[MIT](LICENSE)

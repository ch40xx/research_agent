# Spec: Watch v1, a cross-checked weekly Report on the agent-framework ecosystem

Status: ready-for-agent

Vocabulary follows [GLOSSARY.md](../../GLOSSARY.md). Decisions trace to the ADRs in [docs/adr/](../../docs/adr/), 0001 through 0015.

## Problem Statement

I want to keep an eye on a topic I care about, starting with the agent-framework ecosystem, and once a week learn what moved without reading every changelog, blog and announcement myself. Summaries written by an LLM can't be trusted on their own: they can state version numbers, features and deprecations that the Source never said. I need a Report where every Claim is backed by a passage from a real Source, I can see what was dropped and why, and a number tells me how often the Critic lets a false Claim through.

## Solution

I describe a Watch in a TOML file: the Topic, its Seeds, the time window and a budget. I run one command, from my shell or from cron. For each Seed, a Researcher reads that week's Releases and may follow links and search the web within the budget to explain what changed and why it matters. A Discovery branch searches the Topic at large for things no Seed covers. Every Claim carries the Evidence it rests on, and a Critic that sees only the Claim and its Evidence rules on it. A Claim that isn't supported goes back to the Researcher that wrote it for at most two revisions, then it's dropped. The Report leads with Highlights: three supported Claims (none in a quieter week) and a short summary, which is itself checked. Then come one section per Seed, a "Found this week" section, and a footer listing each dropped Claim with its reason, any branch that failed, what budget was hit, which models ran and what it cost. Reports and Claims are stored, and any MCP client can read them. A separate eval measures the Critic's false-accept rate against model labels checked on a human-labelled sample. Code also measures the Report's coverage of each Seed's Releases.

## User Stories

1. As a Watcher, I want to describe a Watch in a plain file (Topic, Seeds, window, budget), so that adding or changing what I track needs no code.
2. As a Watcher, I want the Watch file validated when it's loaded, with a clear message naming the bad field, so that a typo doesn't waste a run.
3. As a Watcher, I want to start a run with one command and a Watch file, so that I can run it by hand or from cron.
4. As a Watcher, I want the window to default to the 7 days ending yesterday (UTC), the last full day, so that a weekly cron job needs no arguments and consecutive weeks leave no gap.
5. As a Watcher, I want to pass an explicit window end date, so that I can re-run or backfill a past week.
6. As a Watcher, I want re-running the same Watch for the same window end date to replace that run's Report and Claims, so that re-runs never duplicate anything.
7. As a Watcher, I want the Report written as a markdown file per Watch and date, so that I can read it anywhere and keep it in git or my notes.
8. As a Watcher, I want each Seed's Releases in the window fetched by plain code, so that the starting material is complete and doesn't depend on the model.
9. As a Watcher, I want a Researcher per Seed to follow links from the Release notes (PRs, docs, blog posts), so that the Report can say why a change matters, not just that it happened.
10. As a Watcher, I want Researchers to run web searches within the budget, so that context missing from the Release notes can still be found.
11. As a Watcher, I want search to supply only URLs, with every page fetched by the agent itself, so that Evidence is always taken from the real page and never from a search provider's summary.
12. As a Watcher, I want one Seed failing (rate limit, model error) not to stop the other Seeds, and the footer to name what failed and why, so that a single problem doesn't cost me the whole Report and a failure never looks like a quiet week.
13. As a Watcher, I want a Discovery branch to search the Topic at large, so that I hear about new projects and announcements I didn't know to watch.
14. As a Watcher, I want Discovery's Claims in a separate "Found this week" section that leaves out the Seeds, so that I can tell tracked projects from new arrivals.
15. As a Watcher, I want every Claim to carry the Source URL and the exact Evidence passage it rests on, so that I can check any line myself.
16. As a Watcher, I want a Claim rejected by code, before any Critic call, when its Evidence doesn't appear in the page text the Researcher was shown, so that invented Evidence is caught without an LLM call.
17. As a Watcher, I want a Critic to rule on each Claim seeing only that Claim and its Evidence, so that it doesn't see the Researcher's reasoning.
18. As a Watcher, I want the Verdict to be supported, partly supported or unsupported, with a short reason, so that a revision knows what to fix.
19. As a Watcher, I want a Claim that isn't supported sent back to the Researcher that wrote it, so that it can narrow the Claim, find better Evidence, or drop it.
20. As a Watcher, I want at most 2 revisions per Claim (so at most 3 checks), then a drop, so that the revise loop always ends.
21. As a Watcher, I want the footer to list each dropped Claim with its last reason, so that I can see what was cut and whether the guard or the Critic cut it.
22. As a Watcher, I want the Report to lead with Highlights (three supported Claims, chosen by the model and copied word for word by code), so that I get the gist first.
23. As a Watcher, I want a summary of at most two sentences, written only from the Highlights and checked by the Critic, so that the first text in the Report is still checked.
24. As a Watcher, I want the summary left out when it fails the Critic, and no Highlights at all in a week with fewer than three supported Claims, so that a quiet week stays short.
25. As a Watcher, I want one section per Seed, with each Claim under the tag of the Release it's about and one Claim per bullet linking to its Source, so that version numbers come from GitHub, not the model, and the Report is easy to scan.
26. As a Watcher, I want a per-run budget (searches, page fetches, revisions, Researcher tokens), so that gathering stops at limits I set while the Claims already drafted still get checked and revised.
27. As a Watcher, I want a run that hits its budget to still write a Report and say in the footer which budget was hit and which Releases weren't covered, so that an unattended cron run still writes a Report.
28. As a Watcher, I want the footer to list the models used, tokens and estimated cost, so that I know what each week cost.
29. As a Watcher, I want both roles to default to a local model, so that a weekly run has no model API charges.
30. As a Watcher, I want to set the Researcher's and Critic's model separately through environment variables (model, base URL, key), so that I can use a hosted model for either role.
31. As a Watcher, I want an optional GitHub token, so that I can raise rate limits if I add many Seeds.
32. As an open-source user, I want to run it with a local Ollama model plus a single search key, so that trying it has no model API charges.
33. As an MCP client user, I want to list Watches, so that an agent knows what's being tracked.
34. As an MCP client user, I want to fetch a Watch's latest Report or the one for a given date, so that I can ask "what moved in agent frameworks this week?" from any MCP client.
35. As an MCP client user, I want to search the supported Claims that appeared in Reports, by text and Watch, with their Evidence and Source, so that an agent can answer follow-up questions from checked material.
36. As an MCP client user, I want the MCP server to be read-only, so that no tool call can start a costly run or change stored data.
37. As an evaluator, I want an eval set of about 150 Claims, at least 50 not supported, made from real Researcher output plus perturbed copies of true Claims, so that the false-accept rate rests on enough negatives.
38. As an evaluator, I want labels produced by a blind labeller that sees only a Claim and its Evidence, with every label recording its source, so that labels don't leak what was perturbed or what the Critic said.
39. As an evaluator, I want to blind-label a fixed sample of 30 Claims myself (15 the model labelled supported, 15 not supported), with agreement and disagreements reported, so that the model labels are used only when at least 27 of 30 agree.
40. As an evaluator, I want the set split one-third dev and two-thirds holdout, with the same share of not-supported Claims in each and the holdout run only to record numbers, so that prompt tuning never sees the reported split.
41. As an evaluator, I want the Critic's false-accept rate reported first and its false-reject rate second, so that leniency, the failure that lets false Claims into Reports, is the headline.
42. As an evaluator, I want the Critic eval run on three models (the local default, a local model from a different family, and a hosted non-Claude model) in one command, so that self-agreement (a Critic passing text written by its own model) is measured, not guessed.
43. As an evaluator, I want release coverage computed by code (every Seed Release in the window cited by at least one supported Claim), so that recall needs no labels.
44. As an evaluator, I want every eval run written to a results file with models, split, sizes and label sources, so that any number in the README can be traced to a run.
45. As an interviewer reading the repo, I want every significant design choice to have an ADR naming the rejected alternative, so that I can see the reasoning, not just the code.
46. As a developer, I want every model call to go through one client that logs model, tokens, latency and estimated cost, so that cost and behaviour can be traced.
47. As a developer, I want to record a real run's LLM and web responses and replay them offline, so that the CLI can be tested with no network.
48. As a developer, I want unit tests to make no network calls, so that the suite is fast and deterministic.

## Implementation Decisions

**Watch.** A TOML file validated into a pydantic model (stdlib `tomllib`, no new dependency). Fields: Watch name, Topic, a list of Seeds (GitHub owner/repo for v1), window length in days (default 7), and a budget block. The core holds no Topic-specific code (ADR-0001). The first Watch tracks the agent-framework ecosystem with six Seeds: `langchain-ai/langgraph`, `langchain-ai/langchain`, `openai/openai-agents-python`, `modelcontextprotocol/python-sdk`, `pydantic/pydantic-ai`, `crewAIInc/crewAI`. The window covers the N days ending on the window end date, in UTC. A Release counts if its publish time is after the window start and at or before the window end. Drafts and pre-releases don't count. Exact boundaries: see Interfaces > Window. Backfilling a past week reproduces its Releases, but links, search and Discovery see today's web.

**Budget.** Per-run defaults: 10 searches, 30 page fetches and a Researcher token cap (its default is set from the first thin run). Each Claim also gets at most 2 revisions. Discovery's share defaults to 3 searches and 8 fetches. The rest is split evenly, rounded down, across the Seeds that have Releases in the window, and leftover units go one each to Seeds in Watch-file order. A Seed with no Releases in the window gets no branch, and its section says so. The token cap counts Researcher tokens only and is split evenly across all branches, Discovery included. Critic and Highlights calls are bounded instead by the number of Claims (at most 3 checks each) plus three calls after the merge. Fetching Releases is plain code and doesn't count against the budget. Every external call has a timeout. When a branch hits any share, it stops gathering. Its drafted Claims still get their Critic checks and their revisions (at most 2 each), but those revisions can't fetch or search. A Budget hit is recorded when a fetch or search is refused, not when a share is merely used up. These limits are the graph's stop conditions. v1 is sized for about six Seeds on one 16 GB GPU (ADR-0008, ADR-0011, ADR-0013).

**Ports.** Every network call (LLM, GitHub, search, page fetch) goes through one of two ports. That makes them the test boundary and the record/replay boundary.

- *LLM port:* the client copied from Project 1 (`triage_agent`, ADR-0007), extended to a per-role model, base URL and key (Researcher, Critic), plus tool calling. It logs model, input/output tokens, latency and estimated cost per call. The local default is `qwen3.5:9b` with reasoning off for both roles (ADR-0011). Reasoning is turned off only for local Ollama models; a hosted `provider:name` model runs with its provider's default, because some (D10) reject a request that disables it (user, 2026-12-10, ticket 15).
- *Web port:* three operations.
  - **Releases:** the Releases for a Seed in a window, from the GitHub Releases API with an optional token. The token is sent only to the GitHub API.
  - **Fetch:** a page's text. Only http(s) URLs on public hosts are fetched, and the text is cut to a fixed limit (`FETCH_MAX_CHARS`). The `[... truncated ...]` marker is appended after the cut and doesn't count toward the limit.
  - **Search:** returns URLs only. It uses Tavily, a search API built for agents, called with direct HTTPS requests through `httpx`, not the Tavily SDK (ADR-0002).

  Fetch and search count against the budget.

**Record/replay.** Both ports can be wrapped by a recorder and a replayer. The recorder saves responses only, never requests or credentials. Each response is stored under a stable key:

- Web: the operation plus the Seed and window, the URL, or the query.
- LLM: the branch, the role, and the turn number within that branch. The three calls after the merge use the branch name `merge`. Eval calls are keyed by model and labelled-set row instead.

The replayer serves recorded responses back. It raises an error naming any key it has no recording for. This is what lets the CLI run offline. After a prompt edit, replay still serves the old model output, so prompt quality is judged by evals and live runs, not by replay (ADR-0014).

**Graph (LangGraph).** Plain code loads the Watch and fetches each Seed's Releases. Then LangGraph's Send API starts one parallel branch per Seed that has Releases, plus one Discovery branch (ADR-0009). Each branch runs its own Researcher → guard → Critic → revise loop:

- **Researcher:** a tool-using agent (fetch, search) that drafts Claims.
  - Each Claim states its text, its Source URL, the Evidence passage, and, for Seed branches, the Release it's about.
  - The Researcher doesn't state version numbers. The Report shows each Seed Claim under its Release tag (ADR-0015).
  - A Claim about why a change matters needs Evidence that states the reason.
- **Guard:** deterministic code checks each Claim's Evidence against the exact text the Researcher was shown for that Source URL. That text is either the fetched page or, for a Release, the notes of the Release the Claim names.
  - A Release-sourced Claim's Source URL is the Release's GitHub page, and that page counts as shown. For a Claim sourced from a linked page, the guard checks only that the named tag is one of this Seed's Releases in the window, not that the Claim is about it, so its coverage credit rests on the Researcher's tag.
  - Matching normalises whitespace, quote and dash characters, and markdown symbols.
  - A Claim is rejected without a Critic call if its Source URL wasn't fetched or shown in this branch, if its Evidence isn't found, or if it names a tag outside this Seed's Releases in the window. A Release's GitHub title counts as its tag: a Claim that names a Release by its title passes this check and is stored under the Release's tag (user, 2026-12-10, ticket 14). The rejection is a guard check recorded as "unsupported", with one of the three guard reasons in Interfaces (ADR-0012).
- **Critic:** gets one Claim and its Evidence, passed as delimited data rather than instructions. It returns a Verdict (supported / partly supported / unsupported) with a reason (ADR-0003).
  - Only "supported" is published. "Partly supported" counts as not supported everywhere: in revisions, Reports, evals and label agreement.
  - A Critic error, or output that can't be parsed, is recorded as "unsupported" with the error as its reason. In the Critic eval a parse failure is its own outcome instead (see Interfaces > Evals).
- **Revise loop:** a Claim that isn't supported goes back to the same branch's Researcher with the reason. It gets at most 2 revisions, so at most 3 checks. After that it's dropped and recorded with its last reason.
- **Discovery:** its Researcher gets the Seed list and is told to skip those projects. Plain code also filters out any Discovery Claim whose Source URL is in a Seed's repo (rule in ticket 09). Discovery doesn't check when a page was published, so its section is called "Found this week".
- **Failure:**
  - A failed fetch or search (a broken link, a timeout) goes back to the Researcher as a tool error, and the branch carries on.
  - A Critic error counts against that one Claim only (above).
  - A Seed whose Releases fetch fails gets no branch; its section and the footer say so.
  - A branch fails only when its Researcher's model call fails. It then stops, keeps the Claims already supported, and records its error kind (the exception's class name).
  - The other branches carry on.

Merging the branches is plain code. There are four LLM call sites at run time:

- the Researcher, which decides what matters and writes it up;
- the Critic, which decides whether this Evidence supports this Claim;
- Highlights selection, which decides importance;
- the Highlights summary, which writes the two sentences.

Selection returns three Claim IDs, and code copies their text from the run. Any supported Claim can be picked, Discovery's included. Unless it returns three distinct IDs of supported Claims, the Report has no Highlights. Selection and the summary use the Researcher's model. The summary goes through the Critic with the three Highlighted Claims as its Evidence. The guard doesn't apply to the summary, because code supplied that text (ADR-0010).

**Report.** Rendered as markdown by plain code. Order:

1. Highlights, only when at least three Claims are supported. The summary appears only if it passed.
2. One section per Seed, with its Claims grouped under their Release tags.
3. "Found this week" (Discovery).
4. A footer listing:
   - each dropped Claim with its last reason;
   - each failed branch with its error kind;
   - budget hits;
   - uncovered Releases;
   - models used, tokens and estimated cost.

It's written to one file per Watch and window end date.

**Store.** SQLite (stdlib, a single local file). One run is keyed by (Watch, window end date). It records models, budget usage, cost, release coverage, the Report text, and every Claim with its Source, Evidence and Release, each of the Claim's Verdicts with its revision history, and whether it was dropped. A Seed whose Releases couldn't be fetched is left out of coverage. A re-run with the same key replaces the old run's rows and file only once the new run has written its Report. A re-run that writes no Report leaves the old one in place (ADR-0006). The run command exits non-zero only when no Report was written. The full list of no-Report cases is in Interfaces.

**CLI.** Commands:

- run a Watch (optional window end date; optional record or replay directory);
- run evals (critic or recall; split; models);
- export Claims for labelling;
- serve MCP.

Runs start only from the CLI, and scheduling is the Watcher's cron (ADR-0006).

**MCP server (read-only, fastmcp).** Tools:

- list Watches;
- get a Report (latest or by date);
- search Claims (text, Watch). It returns only supported Claims that appeared in a Report, with their Evidence and Source URL.

There is no run tool and no write tool.

**Evals (ADR-0004, ADR-0005).**

- *Critic eval:* run on labelled (Claim, Evidence) pairs.
  - The headline is the false-accept rate: the share of Claims labelled not supported that the Critic ruled supported. The false-reject rate comes second.
  - Every rate is shown with its counts (k of n).
  - It's reported for each model: `qwen3.5:9b`, `gemma4:12b` and one hosted non-Claude model (D10: `openrouter:meta/muse-ember-1.1:free`).
- *Recall:* release coverage. Each run computes it for its footer and stores it, and the recall eval collects it from stored runs.
- *Labelled set:* one JSONL file, with one row per Claim. The row fields and the steps that fill them are in Interfaces > Labelled set.
  - The export command samples first-version Researcher drafts from the store.
  - A fresh Claude subagent writes the perturbed copies outside the run. A different fresh subagent labels every row blind.
  - The split is one-third dev and two-thirds holdout, with the same share of not-supported Claims in each. The holdout is never used while tuning prompts.
- *Audit:* the Watcher labels 30 Claims without seeing the model's labels: 15 the model labelled supported and 15 not supported. The model labels are used only if at least 27 of 30 agree on supported vs not supported. Below that, no headline number is published: the labeller prompt is fixed and the set relabelled.
- *Results:* every eval run writes a results file. README and docs report numbers only from these files. v1 measures a baseline and sets no targets.

**Approval.** No human-approval gate in v1. External calls are reads, and writes are local and idempotent (ADR-0006).

## Interfaces

These are pinned before the build. Builders implement these names, and testers assert on them. A ticket may add to this section, but must not change it silently.

**Names and paths.**
- Package `research_agent` in `src/research_agent/`.
- Console script `research-agent`, declared under `[project.scripts]` and built with argparse.
- LLM client in `src/research_agent/llm/client.py`; CLI in `src/research_agent/cli.py`.
- Store: `data/research_agent.sqlite`, overridden by `RESEARCH_AGENT_DB`.
- Reports: `reports/<watch name>/<end date>.md`.
- Both paths are relative to the working directory. The README's cron line `cd`s into the repo first.
- Dependencies, with minimum versions as in Project 1's `pyproject.toml`:
  - `openai`, `langgraph` and `pydantic`;
  - `httpx`, declared directly;
  - `fastmcp`, from ticket 11.

  Each one has a one-line reason as a comment in `pyproject.toml`.
- HTML becomes text with stdlib `html.parser`.
- The Makefile loads `.env` with `uv run --env-file .env`. `.env.example` lists every variable.

**Watch file.** Unknown keys are an error. A `discovery_*` value larger than its total is an error.
```toml
name = "agent-frameworks"   # the Watch key; ^[a-z0-9][a-z0-9-]*$
topic = "agent-framework ecosystem"
seeds = ["langchain-ai/langgraph"]   # each ^[A-Za-z0-9-]+/[A-Za-z0-9._-]+$
window_days = 7
[budget]                    # optional; every key optional
searches = 10
fetches = 30
researcher_tokens = 200000  # placeholder until the first live run with fetch
revisions = 2
discovery_searches = 3
discovery_fetches = 8
```

**Window.**
- `end_date` defaults to yesterday in UTC, the last full day.
- The window ends at 00:00 UTC on the day after `end_date` and starts `window_days` before that.
- `in_window(release, start, end)` is true when `start < published_at <= end` and the Release is neither a draft nor a pre-release. It is a pure function in the core, not in the adapter.

**Ports.**
```python
class LLM(Protocol):
    def chat(self, *, branch: str, role: Literal["researcher", "critic"],
             messages: list[dict], tools: list[dict] | None = None,
             schema: type[BaseModel] | None = None) -> ChatResult: ...

@dataclass
class ChatResult:
    text: str
    tool_calls: list[ToolCall]          # ToolCall(id, name, arguments: dict), arguments already parsed
    parsed: BaseModel | None            # set when schema was given and the reply validated
    model: str
    input_tokens: int
    output_tokens: int
    est_cost_usd: float | None          # None = no known price, shown as "n/a"

class Web(Protocol):
    def releases(self, seed: str, since: datetime) -> list[Release]   # every Release published after `since`, unfiltered
    def fetch(self, url: str) -> Page                                  # Page(url, final_url, text)
    def search(self, query: str) -> list[str]                          # at most 5 URLs

@dataclass
class Release:
    tag: str; url: str; published_at: datetime; body: str; draft: bool; prerelease: bool
```
- **Web errors.** `fetch`, `search` and `releases` raise `WebError(kind, message)`.
  - From `fetch` or `search`, the Researcher receives it as a tool error.
  - From `releases`, that Seed fails.
- **Roles.** The real LLM port holds one client per role.
- **Concurrency.**
  - Every call passes through a client-wide semaphore of size `LLM_MAX_CONCURRENCY`. It defaults to 1, matching Ollama's default `OLLAMA_NUM_PARALLEL=1`.
  - Branches therefore queue inside our own process, and `<ROLE>_TIMEOUT_S` (default 120) measures only the server's work.
- **Context length.**
  - `<ROLE>_CONTEXT_LENGTH` defaults to 4096 and must equal `OLLAMA_CONTEXT_LENGTH`.
  - The client warns when `input_tokens >= <ROLE>_CONTEXT_LENGTH`.
  - A run with fetch needs both values raised. The first live run picks the value.
- **Branches.** `branch` is `owner/repo`, `discovery` or `merge`. It is used for logging, the budget and replay keys. Within one branch, calls run one after another.

**Model replies.**
- **Researcher.** Its tools are `submit_claims(claims)` from ticket 02b, and `fetch(url)` and `search(query)` from ticket 04.
  - Each submitted Claim is `{id, text, source_url, evidence, release_tag}`.
  - A new Claim has `id = null`. Code assigns `<branch>-<n>`, counting from 1 in submit order.
  - In a revision round, the Researcher resubmits the Claims it was given, by `id`. An `id` it leaves out is withdrawn. A withdrawn Claim keeps the `last_reason` and `rejected_by` of the check that sent it back. A revision can't add Claims: a `null` or unknown `id` is ignored.
  - When a Claim in a revision round was rejected with `release tag not in window`, the revision turn also lists the tag and title of every Release the branch was shown, so the Researcher can pick a real one (ticket 17).
  - Discovery Claims have `release_tag = null`.
  - A reply with no tool call gets one reminder. A second one ends drafting for that branch.
- **Critic.** Its reply schema is `{verdict: "supported" | "partly_supported" | "unsupported", reason: str}`. A model error, or a reply that doesn't validate, is stored as `unsupported` with the error as its reason.
- **Highlights selection.** Its reply schema is `{ids: [str]}`. The reply is valid only as exactly three distinct ids of supported Claims, which render in that order.
- **Summary.** Plain text, kept only if it has at most two sentences and the Critic rules it supported. A sentence ends at `.`, `!` or `?` followed by whitespace or the end of the text.

**Claims, checks and drafts.**
- A **draft** is each version of a Claim the Researcher submits. `version` counts from 1.
- A **check** has `by` (`guard` | `critic`), a result and a reason. Only a Critic check is a Verdict.
- The guard's result is always `unsupported`, with one of three reasons:
  - "evidence not found in source";
  - "source not shown in this branch";
  - "release tag not in window".
- A Claim's final status is one of:
  - `supported`;
  - `dropped`: not supported after its revisions;
  - `withdrawn`;
  - `filtered`: a Discovery Claim from a Seed's repo, not listed in the footer.

**Guard matching.**
- `normalise(text)` applies these steps, in order:
  1. NFKC, then lowercase.
  2. Map `‘ ’ ‚ ‛ ′` to `'`, `“ ” „ ″` to `"`, and `– — ‒ −` to `-`.
  3. Turn `[text](url)` into `text`.
  4. Remove `*`, `_` and backticks, and `#` or `>` at the start of a line.
  5. Collapse whitespace.
- `evidence_found(evidence, text)` is true when `normalise(evidence)` is a substring of `normalise(text)`.
- Shown pages are keyed by both the requested URL and the final URL, without fragment or trailing slash.
- Only pages shown **in this branch** count.

**Run entry point.**
```python
def run_watch(watch: Watch, *, llm: LLM, web: Web, reports_dir: Path,
              db_path: Path | None = None,      # from ticket 07
              end_date: date | None = None) -> RunResult: ...
# RunResult: report_md: str | None, report_path: Path | None, claims: list[ClaimRecord],
#   failures: list[Failure(branch, kind, message)], budget_hits: list[BudgetHit(branch, limit)],
#   uncovered: list[(seed, tag)], usage: list[UsageRecord(branch, role, model, input_tokens, output_tokens, est_cost_usd)]
# ClaimRecord: id, branch, version, text, source_url, evidence, release_tag, status,
#   last_reason, rejected_by ("guard" | "critic" | None), checks: list[Check(version, by, result, reason)],
#   earlier: list[Draft(version, text, source_url, evidence, release_tag)]  # superseded drafts, oldest first (ticket 07)
```
- `run_watch` writes the Report file, and from ticket 07 the store.
- An error kind is the exception's class name.

**When no Report is written.** The CLI exits non-zero, and any earlier Report for that key stays in place, when:
- the Watch file is invalid;
- every Seed and Discovery failed;
- a replay key is missing, which aborts the run and bypasses branch isolation;
- the top-level graph hits its step limit;
- the store write fails.

When every Seed and Discovery failed, `run_watch` returns a `RunResult` with `report_md=None` and `report_path=None` (no exception); the CLI checks for that and exits non-zero.

Otherwise a Report is written and the exit code is 0.

**Report layout.**
- A footer heading with nothing under it is left out.
- The Cost heading is always shown.
- A tag heading is the GitHub tag, verbatim.
- An empty "Found this week" section says "Nothing found."

```markdown
# <watch name>: week ending <end date>

## Highlights
- <Claim text> ([source](<url>))
- <Claim text> ([source](<url>))
- <Claim text> ([source](<url>))

<summary>

## <owner/repo>
### <release tag>
- <Claim text> ([source](<url>))

## <owner/repo>
No Releases this week.

## <owner/repo>
Releases could not be fetched (see Failed).

## Found this week
- <Claim text> ([source](<url>))

---
### Dropped
- <Claim text>: <last reason> (<guard|critic|withdrawn>)
### Failed
- <owner/repo | discovery>: <error kind>
### Budget hit
- <branch>: <searches|fetches|researcher_tokens>
### Uncovered Releases
- <owner/repo> <tag>
### Cost
- researcher: <model>, <input> in / <output> out, $<cost or n/a>
- critic: <model>, <input> in / <output> out, $<cost or n/a>
```

**Record/replay files.**
- Recordings go in `DIR/llm.json` and `DIR/web.json`. Each is a JSON object that maps a key to a response.
- A recorded failure is stored as `{"error": {"kind", "message"}}`, so replay reproduces it.
- LLM keys:
  - `<branch>|<role>|<turn>`, where the turn counts from 1 for each branch and role;
  - eval calls use `eval|<model>|<row id>`.
- Web keys: `releases|<seed>|<since>`, `fetch|<url>` and `search|<query>`.
- A missing key raises `ReplayMiss(key)`, a `BaseException` so branch isolation can't absorb it: the whole run stops, and the CLI prints the error and exits 1 (user sign-off 2026-12-10).

**Labelled set.**
- One JSONL row per Claim, with these fields:
  - `id`: `<watch>/<end date>/<claim id>`, or `<source id>#p<n>` for a perturbed copy;
  - `claim` and `evidence`;
  - `model_label` and `human_label`;
  - `label`: the resolved value, where the human label wins;
  - `label_source` and `perturbed`;
  - `split`: null until it is assigned.
- Steps, in order:
  1. `research-agent export --watch NAME --out FILE [--n 100]` writes version-1 drafts, Discovery included, sampled with a fixed seed.
  2. Outside the CLI, a fresh subagent writes the perturbed copies. A different fresh subagent fills `model_label` blind.
  3. `research-agent labels split FILE` assigns a split only to rows that have none. Within each label it uses seed 0; dev gets one-third, rounded down, and the rest go to holdout.
  4. `research-agent labels audit FILE --out AUDIT` writes 15 supported and 15 not-supported rows, chosen with seed 0.
     - Each audit row has only `id`, `claim`, `evidence` and an empty `human_label`.
     - If a class has fewer than 15 rows, the command refuses and says so.
     - It samples only rows with no `human_label`, so a repeat audit after a failed one draws 30 fresh rows the Watcher has not seen (user, 2026-12-10, ticket 16).
  5. The Watcher fills `human_label` in the audit file.
  6. `research-agent labels agree FILE AUDIT` copies the human labels into the set. It writes `audit_result.json` with `agreed`, `total`, `passed` (at least 27 of 30) and `disagreements`.
- The how-to lives in `evals/README.md`.
- Pinned by user sign-off (2026-12-10):
  - label strings are exactly `supported`, `partly_supported`, `unsupported`;
  - `split` refuses while any row has no label, and each of the three labels is its own stratum;
  - `passed` also needs `total` == 30;
  - `disagreements` is a list of row ids;
  - `export` refuses an `--out` file that already exists.

**Evals.**
- `research-agent eval critic --set FILE --split dev|holdout --models M1,M2,M3 [--record DIR | --replay DIR]`.
  - A model written as `name` is local Ollama. One written as `provider:name` reads `<PROVIDER>_BASE_URL` and `<PROVIDER>_API_KEY`.
  - It writes `evals/results/critic-<split>-<UTC timestamp>.json`. Each model's entry has:
    - `false_accept` and `false_reject`, each as `{k, n, rate}`;
    - `parse_failures`. A parse failure counts as wrong in both rates.
    - `claude_critic`.
  - The file also records the models, the split, the sizes, the label sources, the git state and the prompt hash.
  - If `audit_result.json` is missing or didn't pass, the file still gets written with `headline: null` and the reason, and the command exits 0.
- `research-agent eval recall --watch NAME` writes `evals/results/recall-<watch>-<UTC timestamp>.json` from every stored run of that Watch.
- `make eval` runs `eval critic --set evals/labelled.jsonl --split holdout --models $(EVAL_MODELS)`.

**MCP tools.** The server opens the store read-only (`mode=ro`).
- `list_watches()` returns `[{name, topic, latest_end_date}]`.
  - `topic` comes from `runs.topic`, which each run writes from its Watch. Rows stored before ticket 11 have NULL there; the newest non-null value wins (user, 2026-12-10).
- `get_report(watch, end_date=None)` returns the Report's markdown: the latest when there's no date, otherwise the one for that date (`YYYY-MM-DD`).
- `search_claims(text, watch=None)` returns `[{claim_id, text, evidence, source_url, release_tag, watch, end_date}]`.
  - It matches by case-insensitive substring.
  - It returns only supported Claims that appeared in a Report, newest first, at most 20.
- An unknown Watch or date returns a tool error that names it.

## Testing Decisions

- **What a good test is:** it checks behaviour visible at a seam (what ends up in the stored Report and Claims, the rendered markdown, CLI output, MCP responses), never prompt strings, node internals or call order.
- **Seam 1 (main): the run entry point.** It takes a Watch plus the LLM and Web ports and returns the stored Report. Tests inject scripted fakes: an LLM fake that answers by role and turn, and a Web fake with canned Releases, pages and search results. It covers:
  - fan-out (each Seed with Releases gets a section; a Seed without Releases gets no branch; Discovery fills "Found this week" and filters out Claims sourced from a Seed's repo);
  - the Evidence guard (invented Evidence is rejected without a Critic call and sent back for revision);
  - the revise loop (rejected three times means dropped and listed with its reason; rejected once then fixed means kept);
  - a budget hit (the Report is still written, the footer names the budget and the uncovered Releases);
  - Highlights (the three picked Claim IDs render their stored text; invalid or duplicate IDs mean no Highlights; a failed summary is left out; under three supported Claims means no Highlights);
  - one Seed failing while the others still report, with the footer naming the failed Seed;
  - a broken link reaching the Researcher as a tool error without failing the branch;
  - a Critic error counting as not supported;
  - idempotent re-run (same key, no duplicates; a re-run that writes no Report leaves the old one in place).
- **Seam 2 (outside): CLI and MCP, offline.** It drives the run and eval commands against a replay directory, and the read-only MCP tools through a fastmcp stdio client on a seeded store.
- **Small pure functions** (Watch validation, the window filter, the budget split, the Evidence matcher, metric maths, release coverage) get direct tests where the logic branches.
- **Prior art in Project 1 (`triage_agent`):** scripted fake completions in `test_llm_client.py` and `test_graph.py`, the fastmcp stdio client in `test_mcp_server.py`, and metric tests in `test_metrics.py`.
- **No network in unit tests.** Evals run separately with `make eval`, which calls the CLI eval command.

## Out of Scope

- X (formerly Twitter) as a Source, which comes after v1 through the official API only and never by scraping (ADR-0002).
- Research papers as a Source type, and any second Watch built or evaluated.
- Trend detection ("what's emerging in fashion in a city") (ADR-0001).
- Cross-week comparison ("still moving since last week"). Reports are stored so it can come later (ADR-0001).
- Corroboration across two Sources (ADR-0003).
- Starting runs from MCP, in-app scheduling, an HTTP API, a web UI (ADR-0006).
- Checking when a Discovery page was published.
- Fine-tuning or training any model.
- A Docker requirement: v1 is a plain CLI, and the default model runs on the host's Ollama.
- A shared package with Project 1 (ADR-0007).

## Further Notes

- **Settled in review (2026-12-09):** the Evidence guard (ADR-0012), the even budget split (ADR-0013), the record/replay keys (ADR-0014) and the Release tag shown by code (ADR-0015). The review reports and the decision log are in `.scratch/watch-v1/review/`.
- **Eval before prompt tuning:** the labelled set needs real Researcher output, so slicing should get a thin end-to-end run working early, then build the eval before tuning prompts. The thin run also measures how often the guard rejects Evidence, and the first live run with fetch (ticket 04) sets the token cap and the page-text limit.

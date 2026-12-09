Status: resolved

# Goldfish Annotated Review Report

**Target:** `.scratch/watch-v1/issues/01-*.md` … `13-*.md` and `.scratch/watch-v1/spec.md` (full files)
**Findings source:** `implementation_readiness_report.md`, items R1–R33 and the nits.
**Date:** 2026-12-09

## How to read this

There are 33 findings. One is ESCALATE, 32 are PROPOSE FIX, and some nits are DECLINE.

Most fixes land in one place: a new `## Interfaces` section in `spec.md`, given in full under **Shared edit A** below. Builders and black-box testers both read the spec, so each ticket points to it and doesn't copy it.
- Rejected alternative: copying contracts into every ticket. The copies drift apart.

The ticket edits are listed under **Shared edit B**.

### Decisions inside the proposed fixes

Each fix below picks an option. Look at these in particular, because they change behaviour rather than wording.

| # | Decision | Rejected alternative (why) | Finding |
|---|---|---|---|
| D1 | `end_date` defaults to **yesterday (UTC)**, the last full day. | Today. A weekly cron job would never cover Releases published on the run date after the run started. | R15 |
| D2 | The Researcher finishes by calling a **`submit_claims` tool**. | A separate structured-output call after the tool loop. That costs one more call per round, and using tools and `response_format` in the same request on Ollama is unverified. | R2 |
| D3 | Claim IDs are **`<branch>-<n>`** in submit order, and a revision keeps its ID. | UUIDs or row ids. A scripted fake can't return them. | R2 |
| D4 | Revisions are **one call per round per branch**, continuing the Researcher's own conversation. Any ID it leaves out counts as withdrawn. | A fresh call per Claim. It loses the fetched pages and makes more calls. | R21 |
| D5 | Fan-out with `Send` from ticket 02b. **Each branch is one node that runs a compiled subgraph** and catches its own errors. | A one-Seed graph in 02 that ticket 05 rebuilds. | R12, R17 |
| D6 | A **semaphore in the LLM client** (`LLM_MAX_CONCURRENCY`, default 1). Branches queue in our own process, so a call's timeout covers only the server's work. | Longer timeouts. Those also hide real hangs. | R25 |
| D7 | **No Report is written when every Seed and Discovery failed.** The old Report stays and the exit code is non-zero. | Writing an all-failed Report, which would replace last week's good one. | R4, R27 |
| D8 | In evals, **a Critic parse failure counts as wrong in both rates** and is reported separately. Run-time behaviour is unchanged: it still counts as "unsupported". | Counting it as "unsupported", which lowers a model's false-accept rate when it fails to parse. | R33 |
| D9 | The Watcher **records the replay fixtures live** with one `make` target each, after the ticket 10 and 13 code lands. | Recording a run against fakes. ADR-0014 asks for real model output. | R6 |
| D10 | **The hosted eval model is your choice.** The spec only fixes the `provider:name` format. | Picking one for you. It costs money and needs your key. | R5 |

---

## Shared edit A: new `## Interfaces` section in `spec.md`

Location: insert after "Implementation Decisions" and before "Testing Decisions", that is, after line 166. The text below is the full replacement string.

````markdown
## Interfaces

Pinned before the build. Builders implement these names and testers assert on them. A ticket may add to this section, but not change it silently.

**Names and paths.**
- Package and code:
  - package `research_agent` in `src/research_agent/`;
  - console script `research-agent`, declared under `[project.scripts]`, built with argparse;
  - LLM client in `src/research_agent/llm/client.py`, CLI in `src/research_agent/cli.py`.
- Output paths, both relative to the working directory (the README's cron line `cd`s into the repo first):
  - store `data/research_agent.sqlite`, overridden by `RESEARCH_AGENT_DB`;
  - Reports `reports/<watch name>/<end date>.md`.
- Dependencies, with minimum versions as in Project 1's `pyproject.toml`:
  - `openai`, `langgraph`, `pydantic`;
  - `httpx`, declared directly rather than pulled in through langgraph;
  - `fastmcp`, from ticket 11.
- HTML becomes text with stdlib `html.parser`.
- `.env` is loaded by the Makefile (`uv run --env-file .env`), and `.env.example` lists every variable.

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
- `in_window(release, start, end)` is true when `start < published_at <= end` and the Release is neither a draft nor a pre-release. It's a pure function in the core, not in the adapter.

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
- **Errors:**
  - `fetch` and `search` raise `WebError(kind, message)`, which the Researcher receives as a tool error.
  - `releases` raises `WebError` too, and that Seed fails.
- **Roles and branches:**
  - The real LLM port holds one client per role.
  - `branch` is `owner/repo`, `discovery` or `merge`. It's used for logging, the budget and replay keys.
  - Within one branch, calls run one after another.

**Model replies.**
- **Researcher** tools:
  - `submit_claims(claims)`, from ticket 02b;
  - `fetch(url)` and `search(query)`, from ticket 04.

  Each submitted Claim is `{id, text, source_url, evidence, release_tag}`.
  - A new Claim has `id = null`, and code gives it `<branch>-<n>`, counting from 1 in submit order.
  - In a revision round, the Researcher resubmits the Claims it was given, by `id`. An `id` it leaves out is withdrawn.
  - Discovery Claims have `release_tag = null`.
  - A reply with no tool call gets one reminder. A second such reply ends drafting for that branch.
- **Critic:**
  - Schema: `{verdict: "supported" | "partly_supported" | "unsupported", reason: str}`.
  - A model error or a reply that doesn't validate is stored as `unsupported`, with the error as its reason.
- **Highlights selection:** schema `{ids: [str]}`. It's valid only as exactly three distinct ids of supported Claims, and they render in that order.
- **Summary:** plain text. It's kept only if it has at most two sentences and the Critic rules it supported. Sentences end at `.`, `!` or `?` followed by whitespace or the end of the text.

**Claims, checks and drafts.**
- A **draft** is each version of a Claim the Researcher submits. `version` counts from 1.
- A **check** has `by` (`guard` | `critic`), a result and a reason. Only a Critic check is a Verdict.
- The guard's results are all `unsupported`, with one of three reasons:
  - "evidence not found in source";
  - "source not shown in this branch";
  - "release tag not in window".
- A Claim's final status is one of:
  - `supported`;
  - `dropped`: not supported after its revisions;
  - `withdrawn`;
  - `filtered`: a Discovery Claim from a Seed's repo, not listed in the footer.

**Guard matching.**
- `normalise(text)` applies, in order:
  1. NFKC, then lowercase.
  2. Map `‘ ’ ‚ ‛ ′` to `'`, `“ ” „ ″` to `"`, and `– — ‒ −` to `-`.
  3. Turn `[text](url)` into `text`.
  4. Remove `*`, `_` and backticks, and remove `#` or `>` at the start of a line.
  5. Collapse whitespace.
- `evidence_found(evidence, text)` is true when `normalise(evidence)` is a substring of `normalise(text)`.
- Shown pages are keyed by both the requested URL and the final URL, each without its fragment or trailing slash. Only pages shown **in this branch** count.

**Run entry point.**
```python
def run_watch(watch: Watch, *, llm: LLM, web: Web, reports_dir: Path,
              db_path: Path | None = None,      # from ticket 07
              end_date: date | None = None) -> RunResult: ...
# RunResult: report_md: str | None, report_path: Path | None, claims: list[ClaimRecord],
#   failures: list[Failure(branch, kind, message)], budget_hits: list[BudgetHit(branch, limit)],
#   uncovered: list[(seed, tag)], usage: list[UsageRecord(branch, role, model, input_tokens, output_tokens, est_cost_usd)]
# ClaimRecord: id, branch, version, text, source_url, evidence, release_tag, status,
#   last_reason, rejected_by ("guard" | "critic" | None), checks: list[Check(version, by, result, reason)]
```
- `run_watch` writes the Report file, and the store from ticket 07.
- An error kind is the exception's class name.

**When no Report is written.** The CLI exits non-zero, and any earlier Report for that key stays in place, when any of these happen:
- the Watch file is invalid;
- every Seed and Discovery failed;
- a replay key is missing, which aborts the whole run and bypasses branch isolation;
- the top-level graph hits its step limit;
- the store write fails.

Otherwise a Report is written and the exit code is 0.

**Report layout.**
- An empty footer heading is left out.
- The Cost heading is always shown.
- Each tag heading is the Release tag exactly as GitHub gives it.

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

An empty "Found this week" section says "Nothing found."

**Record/replay files.**
- `DIR/llm.json` and `DIR/web.json`, each a JSON object that maps a key to a response.
- A recorded failure is stored as `{"error": {"kind", "message"}}`, so replay reproduces it.
- LLM keys:
  - run calls: `<branch>|<role>|<turn>`, where the turn counts from 1 for each branch and role;
  - eval calls: `eval|<model>|<row id>`.
- Web keys: `releases|<seed>|<since>`, `fetch|<url>` and `search|<query>`.
- A missing key raises `ReplayMiss(key)`.

**Labelled set.**
- One JSONL row per Claim, with these fields:
  - `id`: `<watch>/<end date>/<claim id>`, or `<source id>#p<n>` for a perturbed copy;
  - `claim`, `evidence`;
  - `model_label`, `human_label`;
  - `label`: the resolved label, where human wins;
  - `label_source`, `perturbed`;
  - `split`: null until it's assigned.
- Steps, in order:
  1. `research-agent export --watch NAME --out FILE [--n 100]` writes version-1 drafts. It includes Discovery and uses a fixed seed.
  2. Outside the CLI: a fresh subagent writes the perturbed copies, and a different fresh subagent fills `model_label` blind.
  3. `research-agent labels split FILE` gives a split only to rows that have none:
     - it works within each label, with seed 0;
     - dev gets one-third of each label, rounded down.
  4. `research-agent labels audit FILE --out AUDIT` writes 15 supported and 15 not-supported rows, with seed 0. Each audit row holds only `id`, `claim`, `evidence` and an empty `human_label`. If a class has fewer than 15 rows, it refuses and says so.
  5. The Watcher fills in `human_label` in the audit file.
  6. `research-agent labels agree FILE AUDIT` copies the human labels into the set and writes `audit_result.json`, with `agreed`, `total`, `passed` (at least 27 of 30) and `disagreements`.
- The how-to lives in `evals/README.md`.

**Evals.**
- `research-agent eval critic --set FILE --split dev|holdout --models M1,M2,M3 [--record DIR | --replay DIR]`.
  - A model written as `name` is local Ollama. One written as `provider:name` reads `<PROVIDER>_BASE_URL` and `<PROVIDER>_API_KEY`.
  - It writes `evals/results/critic-<split>-<UTC timestamp>.json`. For each model the file holds:
    - `false_accept` and `false_reject`, each as `{k, n, rate}`;
    - `parse_failures`, where a parse failure counts as wrong in both rates;
    - `claude_critic`.
  - The file also records the models, split, sizes, label sources, git state and prompt hash.
  - If `audit_result.json` is missing or didn't pass, the file still gets written with `headline: null` and the reason, and the command exits 0.
- `research-agent eval recall --watch NAME` writes `evals/results/recall-<watch>-<UTC timestamp>.json` from every stored run of that Watch.
- `make eval` runs `eval critic --set evals/labelled.jsonl --split holdout --models $(EVAL_MODELS)`.

**MCP tools.** The server opens the store read-only (`mode=ro`). An unknown Watch or date returns a tool error that names it.
- `list_watches()` returns `[{name, topic, latest_end_date}]`.
- `get_report(watch, end_date=None)` returns the Report's markdown: the latest one when there's no date, otherwise the one for `YYYY-MM-DD`.
- `search_claims(text, watch=None)` returns `[{claim_id, text, evidence, source_url, release_tag, watch, end_date}]`.
  - It matches by case-insensitive substring.
  - It returns supported Claims that appeared in a Report, newest first, at most 20.
````

---

## Shared edit B: ticket changes

Every ticket gets its acceptance items reworded to point to `spec.md > Interfaces`, and its `## Contract` replaced by "Interfaces: <the named parts>" plus the observable checks below. The changes per ticket:

| Ticket | Blocked by (new) | Change |
|---|---|---|
| 01 | none | Paths to the Project 1 files, and what to keep or drop (R7).<br>`client_for_model(spec)` (R5).<br>A semaphore and `<ROLE>_TIMEOUT_S` (R25).<br>The context-length warning moves here from 02 and is tested at client level (R20).<br>`.env` loaded through the Makefile, plus `.env.example` (R10).<br>Wording of the pytest item (nit). |
| **02a** (new) | 01 | Watch model, CLI `run`, GitHub adapter, `in_window`, both ports, fakes, and a Report that lists each Seed's Releases in the window with no Claims yet. Demoable without an LLM (R12, R15, R18). |
| **02b** (was 02) | 02a | Graph with `Send` fan-out over all Seeds, branch subgraph, reducers and step limit (R17); `submit_claims`, guard and Critic (R2, R16); rendering in the full layout (R13); `guard_rejected` log line; the live run becomes a Watcher step (R19). |
| 03 | 02b | Revision rounds as in D4, and the Dropped line shows who rejected the Claim (R21). |
| 04 | **03** | Fetch limit, HTML to text, the address checks, and adapter tests with a mocked transport (R22); Tavily over direct HTTPS with at most 5 URLs; the three guard reasons, guard scope "in this branch" and the release-tag check (R23). |
| 05 | 02b | Retitle to "Failure isolation, no-Release Seeds and release coverage". Releases are fetched before fan-out; a failed fetch shows in its section and under Failed; error kind is the class name; Discovery failures; coverage means "names it as its Release" (R24). The README explains Ollama queueing and the semaphore, with a note that it was checked (nit). |
| 06 | 03, 04, 05 | `split_budget` returns a `discovery` entry; tokens are input plus output; checked before each call; reaching a share sends a tool error that tells the Researcher to submit now; every fetch attempt counts; the token cap is soft for revisions; revision limits aren't Budget hits; placeholder default; a negative remainder is an invalid Watch (R26). |
| 07 | 03, 05, **06** | Table outline and write order (R27); `db_path`; the no-Report conditions (R4); default end date (D1); reword "Every run is stored" (nit). |
| 08 | 03, 05 | Text comes from the run, not SQLite; error and sentence rules; order; "duplicate" added back to the contract (R28). |
| 09 | 04, 06, **08** | Repo prefix rule; "filter out"; a Discovery failure line; the empty section (R29). |
| 10 | 04, **06**, 07, 08, **09** | Key format and files (R30); recorder stores errors; `ReplayMiss` aborts the run; Seam 2 passes `--end-date`; fixture Watcher step `make record-fixture` (R6); the library check moves to Claude before the ticket is sent out. |
| 11 | 07 | Return shapes; reuse Project 1's `mcp_server.py` patterns (R31); reword "any MCP client" (nit). |
| 12 | 07 | Row schema and the `labels split | audit | agree` commands (R3, R32). |
| 13 | 10, 12 | Model specs, `--record`/`--replay`, parse failures, results file, `make eval`, `claude_critic`, Project 1 reuse (R5, R33); fixture Watcher step `make record-eval-fixture` (R6). |

### Other spec edits

These sit outside the new section.

| Line | Change |
|---|---|
| 20 (story 4) | "the 7 days ending on the run date" becomes "the 7 days ending yesterday (UTC), the last full day". This is D1. |
| 68 | Add after the window sentence: "Exact boundaries: see Interfaces > Window." |
| 78 | "called over plain HTTP with no new dependency" becomes "called with direct HTTPS requests through `httpx`, not the Tavily SDK". |
| 95–98 | "fetched or shown in this run" becomes "fetched or shown in this branch". Add: "A linked-page Claim whose tag isn't one of this Seed's Releases in the window is rejected with 'release tag not in window'." |
| 101 | Append: "In the Critic eval a parse failure is its own outcome instead (see Evals)." |
| 107 | "A branch fails only when its Releases fetch or its Researcher's model call fails" becomes: "A Seed whose Releases fetch fails gets no branch; its section and the footer say so. A branch fails only when its Researcher's model call fails." |
| 117 | "code copies their stored text" becomes "code copies their text from the run". |
| 133 | Append: "The full list of no-Report cases is in Interfaces." |
| 159 | Point the row fields to Interfaces > Labelled set. |
| 181 | Delete "per-role model selection reaching the client". It's tested in the client's unit tests (ticket 01), because the Seam 1 fake replaces the whole port. |
| 203 | "sets the token cap and the page-text limit" becomes "and the first live run with fetch (ticket 04) sets the token cap and the page-text limit". |

### Outside the target

These are small, and part of the same apply step if you accept them.
- `GLOSSARY.md` Label entry: "by the user" becomes "by the Watcher".
- `GLOSSARY.md`: add **Draft**: "Each version of a Claim the Researcher submits, before any check."
- ADR-0005 line 7: "the user" becomes "the Watcher".
- `decisions.md`: append D1–D10, each with its rejected alternative.

---

## Prioritized Findings & AI Suggestions

### [Issue 1] [`IR, ST, CD`] - Severity: Blocker
*   **Affected Scope:** [02 L46](../issues/02-thin-end-to-end-run.md#L46); [01 L17-18](../issues/01-skeleton-and-llm-client.md#L17-L18); [04 L27-29](../issues/04-researcher-fetch-and-search.md#L27-L29) (R1, ports and core types)
*   **Discrepancy Description:** These are all undefined:
    - what `run_watch` returns;
    - what a fake `llm` or `web` must implement;
    - how one `llm` argument covers two roles;
    - how the branch and turn reach the port;
    - whether a failed fetch raises or returns a value.
*   **Rationale:** Every Seam 1 test builds fakes against these. Ticket 10's keys need the branch.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. The spec names the ports (L72–80) but never gives their signatures. I wrote the `## Contract` sections, and they don't close the gap.
*   ***Proposed Edit:*** Shared edit A: "Ports" and "Run entry point". Tickets 02a, 02b and 04 point to them.

### [Issue 2] [`IR, ST, CD`] - Severity: Blocker
*   **Affected Scope:** [02 L25-27](../issues/02-thin-end-to-end-run.md#L25-L27); [08 L13-14](../issues/08-highlights-and-summary.md#L13-L14); [spec L117](../spec.md#L117) (R2, reply formats and Claim IDs)
*   **Discrepancy Description:** None of these is defined:
    - the Researcher's Claim output;
    - the tool names;
    - how the Researcher signals it is done;
    - the Critic's Verdict strings;
    - the selection reply;
    - Claim IDs.
*   **Rationale:** A scripted fake can't produce replies that the code will parse, and it can't return IDs made at run time.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. Decisions D2 and D3. Project 1's `chat_structured` (`triage_agent/llm/client.py:199`) already does JSON-schema output, returning `None` when validation fails, so the Critic and selection replies reuse it.
*   ***Proposed Edit:*** Shared edit A: "Model replies" and "Claims, checks and drafts".

### [Issue 3] [`IR, ST, CD`] - Severity: Blocker
*   **Affected Scope:** [12 L10-13, L20-26](../issues/12-labelled-set-export-and-audit.md#L10-L26); [13 L11, L15](../issues/13-critic-and-recall-evals.md#L11-L15); [spec L159-163](../spec.md#L159-L163) (R3, labelled-set row)
*   **Discrepancy Description:**
    - A single `label` field can't hold both the model label and the human label that `agreement()` compares.
    - The split needs labels, but it's assigned at export, before any labels exist.
    - Rows have no `id`.
*   **Rationale:** The workflow can't be carried out as written.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. Project 1 stores labels per source and resolves them with human winning (`data/store.py:68-77`). Its `label_agreement` (`evals/run_eval.py:180`) and seeded `audit_sample` (`data/label_missing.py:35`) carry over.
*   ***Proposed Edit:*** Shared edit A: "Labelled set". Ticket 12 is rewritten around the export and `labels` commands.

### [Issue 4] [`ST, IR`] - Severity: Blocker
*   **Affected Scope:** [07 L13, L20](../issues/07-store-and-idempotent-rerun.md#L13-L20); [10 L21](../issues/10-record-replay-offline-cli.md#L21); [05 L11-15](../issues/05-fan-out-and-failure-isolation.md#L11-L15) (R4, replay miss vs exit code)
*   **Discrepancy Description:** Under ticket 05, a replay miss inside a Researcher call fails only that branch. A Report is still written, so ticket 07's rule gives exit 0, but ticket 10 requires a non-zero exit.
*   **Rationale:** The builder of ticket 10 has to break one rule or the other.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. A replay miss is a broken test fixture, not a model failure, so it should abort the run. Decision D7 also gives "no Report" a trigger the tester can cause.
*   ***Proposed Edit:*** Shared edit A: "When no Report is written". Tickets 07 and 10 point to it.

### [Issue 5] [`IR, ST, CD`] - Severity: Blocker
*   **Affected Scope:** [13 L9, L19](../issues/13-critic-and-recall-evals.md#L9-L19); [01 L17](../issues/01-skeleton-and-llm-client.md#L17) (R5, three models in one command)
*   **Discrepancy Description:** Two local models and one hosted model can't all be reached through the one base URL and key the Critic role has.
*   **Rationale:** Ticket 13 can't be built on top of ticket 01 as written.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. Decision D10: the format is fixed, and you choose the hosted model.
*   ***Proposed Edit:*** Ticket 01 adds `client_for_model(spec)`: `name` means Ollama, and `provider:name` reads `<PROVIDER>_BASE_URL` and `<PROVIDER>_API_KEY`. Shared edit A: "Evals".

### [Issue 6] [`IR, ST`] - Severity: Blocker
*   **Affected Scope:** [10 L16, L19-22](../issues/10-record-replay-offline-cli.md#L16-L22); [13 L15, L19](../issues/13-critic-and-recall-evals.md#L15-L19) (R6, replay fixtures)
*   **Discrepancy Description:** The Seam 2 tests need live recordings. No ticket says who makes them, where they go or what they look like, and the eval command has no `--replay` flag.
*   **Rationale:** ADR-0014 rules out hand-written scripts, so the fixture can only come from a live run.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. This is decision D9.
    - The builder builds the recorder and the Seam 2 test. The test reads `tests/fixtures/replay/thin/` and skips with a reason when that folder is missing.
    - A Watcher step then records the fixture with `make record-fixture`. It runs `run tests/fixtures/watch.toml --end-date <fixed> --record …`, with one Seed and a small budget.
    - Ticket 13 gets the same pattern with `make record-eval-fixture`.
*   ***Proposed Edit:*** Tickets 10 and 13 each get a "Watcher step (outside the checklist)" block and the `--record`/`--replay` flags. Shared edit A: "Record/replay files".

### [Issue 7] [`IR, ST, CD`] - Severity: Blocker
*   **Affected Scope:** [01 L3, L10, L17-19](../issues/01-skeleton-and-llm-client.md#L3-L19) (R7, copying the client)
*   **Discrepancy Description:** The ticket gives no path to Project 1 and no keep/drop list. `client.py` imports `config.py` and `answers.py`.
*   **Rationale:** A fresh builder can't find the client or decide what to keep.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. I confirmed these symbols in Project 1:
    - `chat` (`client.py:128`);
    - `reasoning_effort="none"` (`client.py:147`);
    - `chat_structured` (`client.py:199`);
    - `embed` (`client.py:231`).
*   ***Proposed Edit:*** Ticket 01 gets these additions:
    - **Source files:** `/home/ch40xx/Projects/triage_agent/src/triage_agent/llm/client.py`, `…/config.py` and `/home/ch40xx/Projects/triage_agent/tests/test_llm_client.py`.
    - **Keep:**
      - `chat` and `chat_structured`;
      - `thinking=False`, which sends `reasoning_effort="none"` (ADR-0011);
      - the price table, with unknown models giving `None`;
      - the timeouts and retries;
      - `make_response` and `fake_client`, with `make_response` extended to build `tool_calls`.
    - **Drop:** `embed`, the `LLM_BACKEND=subagent` path and `answers.py`.
    - **Log fields:** `input_tokens` and `output_tokens`, renamed on purpose from Project 1's `prompt_tokens` and `completion_tokens`.
    - **Names:** package `research_agent`, script `research-agent`.

### [Issue 8] [`IR, CD`] - Severity: Major
*   **Affected Scope:** all tickets (R8, file lists)
*   **Discrepancy Description:** No ticket lists the files it creates or changes, which the readiness standard asks for.
*   **Rationale:** Without file boundaries, slices can collide.
*   ***AI Suggestion:*** ESCALATE
*   ***Justification:*** The finding misreads this project's convention, and the evidence is in a file the reviewer couldn't read. The `to-tickets` skill's template says: "avoid specific file paths or code snippets: they go stale fast". Each `/cycle` builder works on one ticket at a time on one branch, so collisions between parallel slices don't arise. The anchor paths a builder does need are pinned in Shared edit A ("Names and paths").
*   ***Proposed Edit:*** None to the tickets. If you choose "Add the fact", I'll add one line to `docs/agents/issue-tracker.md`: "Tickets name no files; shared paths live in the spec's Interfaces section."

### [Issue 9] [`IR, CD`] - Severity: Major
*   **Affected Scope:** [01 L14](../issues/01-skeleton-and-llm-client.md#L14); [04 L13](../issues/04-researcher-fetch-and-search.md#L13); [spec L78](../spec.md#L78) (R9, dependencies)
*   **Discrepancy Description:** The ticket doesn't settle:
    - the SDK and HTTP client;
    - how HTML becomes text;
    - the CLI library;
    - minimum versions.
*   **Rationale:** Every builder would choose again.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. Project 1's `pyproject.toml` already declares `httpx>=0.29.0`, `langgraph>=1.2.25`, `fastmcp>=4.2.7`, `openai>=3.66.0` and `pydantic>=2.14.4`, so those versions carry over.
*   ***Proposed Edit:*** Shared edit A: "Names and paths". Spec line 78 is reworded as in Shared edit B.

### [Issue 10] [`IR, ST, CD`] - Severity: Major
*   **Affected Scope:** [01 L14](../issues/01-skeleton-and-llm-client.md#L14) (R10, `.env`)
*   **Discrepancy Description:** Nothing loads `.env`. "Only from `.env`" can be read two ways.
*   **Rationale:** A run started by cron would see no keys.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. Project 1's Makefile line 5 has the pattern `ENV_FILE := $(if $(wildcard .env),--env-file .env,)`, and Project 1 has a `.env.example`.
*   ***Proposed Edit:*** Ticket 01's item becomes: "Secrets are read from environment variables, which `.env` may set. The Makefile passes `--env-file .env`, and `.env.example` lists every variable. Nothing is hard-coded."

### [Issue 11] [`IR`] - Severity: Major
*   **Affected Scope:** Blocked-by lines of [04](../issues/04-researcher-fetch-and-search.md#L5), [07](../issues/07-store-and-idempotent-rerun.md#L5), [09](../issues/09-discovery-branch.md#L5) and [10](../issues/10-record-replay-offline-cli.md#L5) (R11, missing edges)
*   **Discrepancy Description:** These dependencies are missing:
    - 04 needs 03;
    - 07 needs 06;
    - 09 needs 08;
    - 10 needs 06 and 09.
*   **Rationale:** Without them, what a tester should expect depends on which ticket lands first, and recordings go stale.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. I checked the new graph and it has no cycle.
*   ***Proposed Edit:*** Shared edit B, "Blocked by" column.

### [Issue 12] [`IR`] - Severity: Major
*   **Affected Scope:** [02, whole ticket](../issues/02-thin-end-to-end-run.md) (R12, 02 too large; also IR M3, "one Seed" vs a list)
*   **Discrepancy Description:** Ticket 02 holds about a dozen parts, too many for one fresh context. Its title also says "one Seed" while the Watch file takes a list.
*   **Rationale:** It's too large for one fresh context.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. Decision D5.
    - Ticket 02a is a vertical slice with no LLM: Watch → Releases → a Report listing each Seed's Releases.
    - Ticket 02b adds the graph with `Send` fan-out over every Seed from the start. That settles the "one Seed" question, and ticket 05 doesn't rebuild the graph.
*   ***Proposed Edit:*** Rename `02-thin-end-to-end-run.md` to `02b-thin-end-to-end-run.md` and add `02a-watch-releases-and-ports.md`. The parts are split as listed in Shared edit B.

### [Issue 13] [`IR`] - Severity: Major
*   **Affected Scope:** 02 L28, 03 L19, 05 L29-33, 06 L23, 08 L25 and 09 L18 (R13, Report layout)
*   **Discrepancy Description:** The headings, bullet format and footer order are never given.
*   **Rationale:** Testers will check exact strings.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid.
*   ***Proposed Edit:*** Shared edit A: "Report layout".

### [Issue 14] [`ST`] - Severity: Major
*   **Affected Scope:** [07 L10](../issues/07-store-and-idempotent-rerun.md#L10); [12 L9](../issues/12-labelled-set-export-and-audit.md#L9); [GLOSSARY L43-45](../../../GLOSSARY.md#L43-L45) (R14, Verdict vs guard rejection; "draft")
*   **Discrepancy Description:** A guard rejection is stored as the value "unsupported", but the glossary defines a Verdict as the Critic's ruling. "Draft" is never defined.
*   **Rationale:** Depending on the reading, the store either keeps guard rejections or loses them.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid.
*   ***Proposed Edit:*** Shared edit A: "Claims, checks and drafts". Add **Draft** to the glossary (Shared edit B, "Outside the target").

### [Issue 15] [`IR, ST, CD`] - Severity: Major
*   **Affected Scope:** [02 L22](../issues/02-thin-end-to-end-run.md#L22); [07 L11](../issues/07-store-and-idempotent-rerun.md#L11); [spec L20, L68](../spec.md#L68) (R15, window and paging)
*   **Discrepancy Description:** The ticket doesn't say:
    - which instant ends the window;
    - whether "the run date" means UTC or local time;
    - how to page through the Releases list.
*   **Rationale:** A Release on the boundary falls in or out depending on the reading, and a busy repo can have more Releases than one page holds.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid.
    - **Window:** decision D1. With "ending on the run date", a cron run on Monday never covers Monday's Releases published after it started: next week's window starts after Monday. Defaulting to yesterday closes that gap.
    - **Paging:** Project 1's `GitHub` class (`data/github.py:83`) pages through the Link header and retries on 403, 429 and 5xx. Two changes: the token becomes optional, and the rate-limit wait gets a cap. The adapter stops paging once a Release is older than `since`.
    - **Unverified:** that the Releases list comes sorted newest first. The ticket asks the builder to check this in GitHub's docs.
*   ***Proposed Edit:*** Shared edit A: "Window" and "Ports" (`releases(seed, since)`). Story 4 changes as listed in Shared edit B. Ticket 02a points to the Project 1 GitHub class.

### [Issue 16] [`IR, ST, CD`] - Severity: Major
*   **Affected Scope:** [02 L26](../issues/02-thin-end-to-end-run.md#L26); [spec L97](../spec.md#L97) (R16, normalisation)
*   **Discrepancy Description:** The ticket doesn't give the character mapping, whether matching ignores case, or what the substring check is.
*   **Rationale:** These rules decide which Evidence passes, and the thin run measures the rejection rate.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. Start from Project 1's `text._norm` and `quoted_in` (`text.py:20, 24`). Project 1 lowercases text and strips quotes only at the ends; the full mapping in Shared edit A replaces that.
*   ***Proposed Edit:*** Shared edit A: "Guard matching". `normalise`, `evidence_found` and `in_window` get direct tests.

### [Issue 17] [`IR, ST, CD`] - Severity: Major
*   **Affected Scope:** [02 L29-32](../issues/02-thin-end-to-end-run.md#L29-L32); [05 L15-18](../issues/05-fan-out-and-failure-isolation.md#L15-L18) (R17, graph shape)
*   **Discrepancy Description:** The ticket doesn't say:
    - whether the branch loop is a subgraph or nodes in the parent graph;
    - how state is merged;
    - what the step limit's value is;
    - what a failed run outputs;
    - whether errors are handled inside the node or by an error handler.
*   **Rationale:** Ticket 05 might have to rebuild the graph. Parallel writes to a plain key raise `InvalidUpdateError`, which CD verified.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. Decision D5.
    - Catch errors inside the node, as Project 1's `draft_reply` does.
    - Set the step limit with Project 1's `recursion_limit_for` (`graph/build.py:62`) and its test.
    - Lists shared across branches use `Annotated[list, operator.add]`.
*   ***Proposed Edit:*** Shared edit A: "Ports" (calls within a branch run one after another) and "When no Report is written". Ticket 02b gets:
    - Each branch is one node. It runs a compiled branch subgraph and catches any exception into a `Failure`.
    - The Researcher node catches its own model error, so the branch keeps its supported Claims.
    - `claims`, `failures` and `usage` use `Annotated[list, operator.add]`.
    - A test with two Seeds proves that the branches merge.
    - Each invoke passes `recursion_limit = recursion_limit_for(...)`.
    - A branch that hits its limit fails as a branch. The top-level graph hitting its limit means no Report.

### [Issue 18] [`IR, ST`] - Severity: Major
*   **Affected Scope:** [02 L19-20, L47](../issues/02-thin-end-to-end-run.md#L19-L47) (R18, Watch validation)
*   **Discrepancy Description:** The ticket doesn't say:
    - whether unknown keys are rejected;
    - which `[budget]` keys exist (they first appear in 06);
    - what `name` and `seeds` may contain.
*   **Rationale:** A Watch file with a typo could pass validation, and the name becomes a directory.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid.
*   ***Proposed Edit:*** Shared edit A: "Watch file". Ticket 02a parses the whole model, and ticket 06 enforces the budget.

### [Issue 19] [`IR, ST, CD`] - Severity: Major
*   **Affected Scope:** [02 L39](../issues/02-thin-end-to-end-run.md#L39) (R19, manual check)
*   **Discrepancy Description:** A ready-for-agent ticket includes a manual live check that no builder can do.
*   **Rationale:** No builder can complete that item.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. Project 1 already has an opt-in `ollama` pytest marker and a `make smoke` target (Makefile line 22). Also, ADR-0012 doesn't ask for this measurement outright: its fuzzy-matching option waits on it.
*   ***Proposed Edit:*** Ticket 02b's checklist item becomes "Each branch logs one line: `guard_rejected=<k> of <n>`." A "Watcher step (outside the checklist)" block follows: run `make smoke` against a real Seed on local Ollama, and note the `guard_rejected` lines in PROGRESS.md. The step is described as the measurement that ADR-0012's fuzzy-matching option waits on.

### [Issue 20] [`ST, CD, IR`] - Severity: Major
*   **Affected Scope:** [02 L33-37, L48](../issues/02-thin-end-to-end-run.md#L33-L48) (R20, context length)
*   **Discrepancy Description:** The ticket doesn't say:
    - what `<ROLE>_CONTEXT_LENGTH` defaults to;
    - that it must match `OLLAMA_CONTEXT_LENGTH`;
    - what "reach" means;
    - why the check sits below the port, where Seam 1 can't see it.
*   **Rationale:** The warning can drift from the real setting or never fire.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. The fix moves the check into ticket 01 and tests it at client level.
*   ***Proposed Edit:*** Ticket 01 gets three items:
    - `<ROLE>_CONTEXT_LENGTH` defaults to 4096, Ollama's default.
    - The client warns when `input_tokens >= context_length`.
    - A unit test covers the warning.

    The README tells the Watcher to set it to the same value as `OLLAMA_CONTEXT_LENGTH`. The live run checks whether Ollama reports prompt tokens counted after it cuts an over-long prompt; this is unverified.

### [Issue 21] [`IR, ST`] - Severity: Major
*   **Affected Scope:** [03 L3, L9, L11, L19](../issues/03-revise-loop-and-drops.md) (R21, how a revision works)
*   **Discrepancy Description:** The ticket doesn't say:
    - what the Researcher receives;
    - whether revisions are batched or one call per Claim;
    - whether a revised Claim keeps its ID;
    - how the Researcher withdraws a Claim;
    - what the Dropped line shows.
*   **Rationale:** The fake's script, and ticket 10's keys, depend on these answers.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. Decision D4.
*   ***Proposed Edit:*** Ticket 03 gets these items:
    - Each round adds one turn to the branch Researcher's own conversation, listing the rejected Claims by ID with their reasons.
    - The Researcher replies with `submit_claims`. A revision keeps its ID and increases `version`, and a missing ID counts as withdrawn.
    - There are at most 2 rounds.
    - The Dropped line is `<text>: <last reason> (<guard|critic|withdrawn>)`.

### [Issue 22] [`IR, ST, CD`] - Severity: Major
*   **Affected Scope:** [04 L9-12](../issues/04-researcher-fetch-and-search.md#L9-L12) (R22, fetch)
*   **Discrepancy Description:** The ticket doesn't give:
    - a text limit;
    - an HTML-to-text rule;
    - DNS resolution or redirect checks;
    - which layer tests the address checks.
*   **Rationale:** A public URL that redirects to `127.0.0.1` gets through, and this is the boundary where outside content enters.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. Project 1's `clean_body(max_chars)` (`text.py:8`) handles the cutting.
*   ***Proposed Edit:*** Ticket 04's Fetch block becomes:
    - Text comes from stdlib `html.parser`, cut with `clean_body` to `FETCH_MAX_CHARS`. The default is 12,000, a placeholder until the first live run.
    - Resolve the host name and refuse the URL unless every address `is_global`.
    - Follow redirects by hand, at most 3, checking each one the same way.
    - Leave a `shortcut:` comment: DNS can change between the check and the connection, which is acceptable for a local CLI.
    - Test it on the real adapter with `httpx.MockTransport` and a stubbed resolver, not through Seam 1.
    - The adapter never sends `GITHUB_TOKEN`.

### [Issue 23] [`ST, IR`] - Severity: Major
*   **Affected Scope:** [04 L14-17](../issues/04-researcher-fetch-and-search.md#L14-L17); [spec L95-98](../spec.md#L95-L98) (R23, guard scope and URLs)
*   **Discrepancy Description:** The guard has four gaps:
    - "In this run" and "shown to the Researcher" disagree when branches run in parallel.
    - URL matching is undefined.
    - A linked-page Claim can name a tag outside the window.
    - There is no reason given for rejecting an unfetched Source.
*   **Rationale:** One branch could cite another branch's page, and a Report could show an invented tag.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. Checking that the tag exists is deterministic and fits ADR-0015.
*   ***Proposed Edit:*** Shared edit A: "Guard matching" and the three guard reasons. Spec lines 95–98 change as listed in Shared edit B.

### [Issue 24] [`IR, ST, CD`] - Severity: Major
*   **Affected Scope:** [05 L3, L9-14, L20](../issues/05-fan-out-and-failure-isolation.md); [spec L89, L107](../spec.md#L107) (R24, Releases fetch and failures)
*   **Discrepancy Description:**
    - The spec fetches Releases before fan-out (L89) but calls a failed fetch a branch failure (L107).
    - "Error kind" is undefined.
    - A failed Discovery branch isn't covered.
    - "Cites" can be read two ways.
*   **Rationale:** A failed fetch would look like "no Releases", which reads as a quiet week.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. This is a contradiction in the spec itself, introduced in my own re-audit fix.
*   ***Proposed Edit:*** Spec line 107 changes as listed in Shared edit B. Ticket 05 gets these items:
    - A Seed whose Releases fetch fails shows "Releases could not be fetched (see Failed)", gets a Failed line, and is left out of `split_budget` and coverage.
    - The error kind is `type(exc).__name__`.
    - Discovery failures appear under Failed as `discovery`.
    - "Covered" means a supported Claim names the Release as its Release.

    Remove the `error_handler` option, so errors are always handled inside the node.

### [Issue 25] [`CD`] - Severity: Major
*   **Affected Scope:** [05 L19](../issues/05-fan-out-and-failure-isolation.md#L19) (R25, queueing vs timeouts)
*   **Discrepancy Description:** Branches queue at Ollama, so time spent waiting can count against the copied client's 120-second timeout, which it retries twice. The call then fails and takes its branch down with it.
*   **Rationale:** A normal six-Seed run could fail for no real reason.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. Decision D6. Whether Ollama holds queued requests open is unverified, and with the semaphore it no longer matters. `OLLAMA_NUM_PARALLEL=1` was checked against Ollama's docs (Context7) on 2026-12-09.
*   ***Proposed Edit:*** Ticket 01 gets a semaphore of size `LLM_MAX_CONCURRENCY` (default 1) around every call, plus `<ROLE>_TIMEOUT_S` (default 120). Ticket 05's README item becomes: "Branches queue in the client (semaphore); `OLLAMA_NUM_PARALLEL` defaults to 1 (checked against Ollama's docs, 2026-12-09)."

### [Issue 26] [`IR, ST, CD`] - Severity: Major
*   **Affected Scope:** [06 L9-15, L21-22](../issues/06-budget-and-stop-conditions.md) (R26, budget rules)
*   **Discrepancy Description:** The ticket doesn't settle:
    - how tokens are counted;
    - when the cap is checked;
    - how "stops gathering" works;
    - what a negative remainder means;
    - Discovery's place in `split_budget`;
    - whether failed fetches count;
    - whether hitting the revisions limit counts as a Budget hit.
*   **Rationale:** Builders would guess, and ticket 09 would break ticket 06's tests.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. Project 1's ADR 0010 pattern applies: check the cap before each call, and allow going over by at most one call (`graph/build.py:148-181`, with tests).
*   ***Proposed Edit:*** Ticket 06 gets these items:
    - Tokens are input plus output.
    - The cap is checked before each Researcher call, so a run goes over by at most one call.
    - Once a branch reaches a share, the next tool call returns "budget reached: submit your Claims now".
    - Every fetch attempt counts, including failed and refused ones.
    - Revision calls after a hit are allowed and counted, so the cap is soft.
    - Hitting the revisions limit drops the Claim and isn't a Budget hit.
    - `split_budget(budget, seeds_with_releases)` returns `{branch: Share}` including `discovery`, from this ticket on.
    - A negative remainder is an invalid Watch.
    - Defaults are as in Shared edit A, with `researcher_tokens` marked as a `shortcut:` placeholder.

### [Issue 27] [`IR, ST, CD`] - Severity: Major
*   **Affected Scope:** [07 L9-13, L21](../issues/07-store-and-idempotent-rerun.md) (R27, store)
*   **Discrepancy Description:** The ticket doesn't give:
    - the schema;
    - who writes the store;
    - the replacement order;
    - how a test redirects the paths.
*   **Rationale:** Tickets 11, 12 and 13 read the store, and a crash halfway through can leave the file and the rows out of step.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. Project 1's `connect()` (`data/store.py:159`) creates the parent directory and the schema.
*   ***Proposed Edit:*** Ticket 07 gets these items:
    - Tables:
      - `runs`: watch, end_date, models, usage, cost, coverage, report_md;
      - `claims`: run, claim_id, branch, version, text, source_url, evidence, release_tag (nullable), status;
      - `checks`: claim row, by, result, reason.
    - Write order:
      1. Render the Report.
      2. Write a temp file.
      3. In one transaction, delete the old run's rows and insert the new ones.
      4. `os.replace` the temp file into place.
      5. Commit. If any step fails, roll back.
    - `run_watch` takes `db_path` and `reports_dir`.
    - Tests trigger "no Report" by making every Seed fail (D7).

### [Issue 28] [`ST, IR`] - Severity: Major
*   **Affected Scope:** [08 L13, L16, L25-27](../issues/08-highlights-and-summary.md) (R28, Highlights edge cases)
*   **Discrepancy Description:** The ticket says "stored text" before the store exists. It also doesn't say how the sentence limit is enforced, what happens when the selection or summary call errors, or what order the Highlights appear in.
*   **Rationale:** Each of these gaps leaves the tester guessing.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid.
*   ***Proposed Edit:*** Shared edit A: "Model replies". Spec line 117 changes as listed in Shared edit B. Ticket 08 gets one item: a selection or summary call that errors leaves that part out. Its contract gets "duplicate" back.

### [Issue 29] [`IR, ST`] - Severity: Major
*   **Affected Scope:** [09 L10, L14, L18](../issues/09-discovery-branch.md) (R29, Seed filter)
*   **Discrepancy Description:** The ticket doesn't give a matching rule, and "drops" collides with ticket 03's dropped Claims.
*   **Rationale:** The tester can't write the case for `crewAIInc/crewAI`.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. Docs sites and PyPI pages aren't matched; the prompt tells Discovery to skip those projects. This is a known limit.
*   ***Proposed Edit:*** Ticket 09 gets these items:
    - A Claim is filtered out when its Source URL, ignoring case, starts with `https://github.com/<owner>/<repo>` followed by `/` or the end of the URL.
    - Its status is `filtered`, it isn't listed under Dropped, and the number filtered is logged.
    - When Discovery fails, its section says so and the footer has a Failed line for it.
    - An empty section says "Nothing found."

### [Issue 30] [`IR, ST`] - Severity: Major
*   **Affected Scope:** [10 L10-15, L19](../issues/10-record-replay-offline-cli.md) (R30, replay keys)
*   **Discrepancy Description:** The ticket doesn't say:
    - how the turn is counted;
    - what the branch names are;
    - that `--end-date` is required in the test;
    - why the choice of library is left to the builder.
*   **Rationale:** Keys could depend on execution order, and a replay run on a later day misses every Releases key.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. Calls within a branch run one after another (Shared edit A), so counting per (branch, role) is deterministic. Choosing a library is a design and dependency decision, so I make it in the explanation before the ticket goes out (CLAUDE.md "Explain before you introduce").
*   ***Proposed Edit:*** Shared edit A: "Record/replay files". Ticket 10 gets these items:
    - The Seam 2 test passes `--end-date`.
    - The full `run` signature: `run <watch.toml> [--end-date YYYY-MM-DD] [--record DIR | --replay DIR]`.
    - The checklist item to "check an existing HTTP record/replay library" is removed. Claude does that check before the ticket goes out.

### [Issue 31] [`IR, CD`] - Severity: Major
*   **Affected Scope:** [11 L9-16, L19-21](../issues/11-read-only-mcp-server.md) (R31, MCP outputs)
*   **Discrepancy Description:** The ticket doesn't give:
    - return shapes;
    - what happens for an unknown Watch;
    - the matching rule;
    - how a test seeds the store;
    - how read-only is enforced.
*   **Rationale:** A tester can't seed the store or check the results.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. Project 1's `mcp_server.py` has `ro_uri` (line 69), `read_only` (line 79), `mask_error_details=True` (line 113) and `run(show_banner=False)` (line 316).
*   ***Proposed Edit:*** Shared edit A: "MCP tools". Ticket 11 gets these items:
    - Reuse Project 1's `ro_uri` and `read_only`, `ToolAnnotations(read_only_hint=True)`, `mask_error_details=True`, logging to stderr and `show_banner=False`.
    - Test the tools with an in-memory `Client(srv)`. Use stdio only to test the entry point, passing `RESEARCH_AGENT_DB` explicitly, because the child process gets a cleaned environment.
    - Prove nothing writes, following Project 1's `test_tools_leave_the_store_untouched`.
    - Seed the store through ticket 07's store functions.

### [Issue 32] [`IR, ST, CD`] - Severity: Major
*   **Affected Scope:** [12 L9, L11-12, L15-18](../issues/12-labelled-set-export-and-audit.md) (R32, export and sampling)
*   **Discrepancy Description:** The ticket doesn't say:
    - the sample size;
    - whether Discovery drafts are included;
    - whether the sampling is repeatable;
    - how the split is rounded;
    - what happens with fewer than 15 rows in a class;
    - where the how-to goes;
    - how the Watcher stays blind to the model labels.
*   **Rationale:** Story 39 asks for a fixed sample.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. Project 1's `audit_sample` uses `AUDIT_SEED=0`.
*   ***Proposed Edit:*** Shared edit A: "Labelled set".

### [Issue 33] [`IR, ST, CD`] - Severity: Major
*   **Affected Scope:** [13 L9-23](../issues/13-critic-and-recall-evals.md); [spec L101, L154-164](../spec.md#L154-L164) (R33, eval outputs and parse failures)
*   **Discrepancy Description:**
    - Parse failures recorded as "unsupported" lower a model's false-accept rate.
    - The results path and format are undefined.
    - What "refuse" produces is undefined.
    - The arguments for `make eval` are undefined.
    - The `claude_critic` flag is missing.
    - The Project 1 eval helpers aren't named.
*   **Rationale:** The headline number could reward a broken model, and ADR-0007 promised helpers that no ticket mentions.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. Decision D8. Project 1 keeps `PARSE_FAIL` separate (`evals/metrics.py:6`).
*   ***Proposed Edit:*** Shared edit A: "Evals". Spec line 101 changes as listed in Shared edit B. Ticket 13 reuses three Project 1 helpers, each named with its path:
    - `run_rows` (`evals/run_eval.py:225`), for resumable runs;
    - `holdout_blockers` (line 166), as the pattern for the audit check;
    - the results metadata in `evals/meta.py`.

    The ticket also gets these notes:
    - Results flag a Claude Critic (ADR-0005).
    - Project 1 found that temperature 0 isn't repeatable across Ollama sessions (Project 1 ADR 0013).

## Nits

| Nit | Suggestion | Edit |
|---|---|---|
| 01 L9: pytest exits with code 5 on an empty suite | PROPOSE FIX | Change "pass on an empty suite" to "pass, with at least one test". |
| Cost is `None` for models with no known price | PROPOSE FIX | Covered by Shared edit A: `est_cost_usd` and "n/a". |
| Highlights order; empty "Found this week"; footer tokens per role | PROPOSE FIX | Covered by Shared edit A. |
| "Prompt tokens" vs "input tokens" | PROPOSE FIX | Use `input_tokens` everywhere (ticket 01, and ticket 02b's item). |
| Tavily `max_results` | PROPOSE FIX | `search` returns at most 5 URLs (Shared edit A). |
| Spec L78 / 04 L13: "over plain HTTP" | PROPOSE FIX | Reworded as in Shared edit B. |
| 05 L19: no "checked" note, and the filler "that's expected" | PROPOSE FIX | Covered by Issue 25. |
| 06 L9 reads as fixed values; 06 L11 "record where" | PROPOSE FIX | Covered by Issue 26. |
| Overclaims: 02 L3, 04 L3, 07 L3, 11 L3 | PROPOSE FIX | 02b: "Every bullet is a Claim the Critic ruled supported."<br>04: "Every linked page it cites is one it fetched itself."<br>07: "Every run that writes a Report is stored."<br>11: "An MCP client on stdio can read the stored Reports and Claims." |
| 10 L3: add the consequence | PROPOSE FIX | Append: "After a prompt edit, replay serves the old output." |
| 13: which runs `eval recall` covers | PROPOSE FIX | Covered by Shared edit A (`--watch`). |
| `data/` and `reports/` relative to the working directory under cron | PROPOSE FIX | Covered by Shared edit A ("Names and paths"). |
| Glossary Label "by the user"; ADR-0005 "the user" | PROPOSE FIX | "the Watcher" (Shared edit B, "Outside the target"). |
| Spec L181: per-role selection at Seam 1 | PROPOSE FIX | Delete it; ticket 01's unit test covers it (Shared edit B). |
| "Headline" vs the Highlights avoid list | DECLINE | The avoid list is about naming the Highlights section. "Headline number" in the eval context doesn't clash with it, and renaming it would touch the spec, ADR-0003 and ADR-0005 for no reader's benefit. |
| Inconsistent spec and ADR reference formats; 02 lists no story numbers | DECLINE | Cosmetic. 02a and 02b get story numbers anyway when they're written. |
| 12: "evaluator" vs "Watcher" | DECLINE | "Evaluator" is the role in stories 37–44. The ticket text uses "Watcher" for the person, and the glossary allows both. |
| ADR-0011 argues about VRAM for parallel contexts, which doesn't fit `OLLAMA_NUM_PARALLEL=1` | DECLINE | Outside the target. I'll note it for the milestone-end ADR pass. |

## Counts

- PROPOSE FIX: 32 findings and 14 nits.
- ESCALATE: 1 (Issue 8).
- CONTEST: 0.
- DECLINE: 4 nits.

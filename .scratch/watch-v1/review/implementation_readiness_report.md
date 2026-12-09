# Stage 9: Implementation readiness (tickets 01–13)

Date: 2026-12-09
Target: `.scratch/watch-v1/issues/01-*.md` through `13-*.md` (the DetailedRange)
Reviewers: egm-implementation-readiness (IR), egm-codebase-details (CD), egm-style (ST)
Context given to the reviewers: spec.md, CLAUDE.md, GLOSSARY.md, ADRs 0001–0015. CD also read Project 1 (`~/Projects/triage_agent`), read-only.

## Verdict: not ready for `/cycle`

| Reviewer | Blocker | Major | Nit |
|---|---|---|---|
| IR | 7 | 29 | 11 |
| CD | 1 | 20 | 6 |
| ST | 2 | 28 | ~30 |
| **Deduplicated** | **7** | **25** | **~15** |

The acceptance criteria follow the spec. Every story from 1 to 48 maps to a ticket.

The gap is in the **shared interfaces**: the port signatures, the formats of model replies, the Claim IDs, the Report layout, the time window and the labelled-set row. A builder in a fresh context would have to invent them. A black-box tester, who sees only the spec, the ticket and its Contract, can't write a test that runs.

The `## Contract` sections added before this review are too thin to close that gap. All three reviewers said so.

**Where most fixes should go.** Most findings fall away once one **Interfaces** section is added to `spec.md`. Builders and testers both read the spec, so the tickets can point to it.
- Rejected alternative: copying the contracts into every ticket. The copies would drift apart as tickets change.

## Blockers

**R1. The ports and core types are undefined.** (IR B1, B2; ST M4, M22; CD M3)
- Undefined pieces:
  - What `run_watch(watch, *, llm, web)` returns.
  - What a fake `llm` or `web` must implement.
  - How a single `llm` argument covers two roles.
  - How the branch and turn reach the port.
  - What a failed fetch looks like: an exception or an error value.
- Branches run in parallel. A fake that counts turns across the whole run would see them in random order.
- Ticket 10 keys recordings by (branch, role, turn). If the port lacks these, ticket 10 has to rewrite it everywhere.
- **Fix** (Interfaces):
  - Port signatures: `llm.chat(*, branch, role, messages, tools=None, schema=None)`, `web.releases(seed, start, end)`, `web.fetch(url)` and `web.search(query)`.
  - A named `WebError`.
  - The fields `run_watch` returns for each Claim: id, text, Source URL, Evidence, Release tag, final Verdict, reason, rejected by (guard or Critic), dropped.

**R2. The formats of model replies and the Claim IDs are undefined.** (IR B3; ST M20; CD M2)
- No ticket defines:
  - the Researcher's Claim output;
  - the tool names and arguments;
  - how the Researcher signals it is done;
  - the Critic's Verdict strings;
  - the reply format of the Highlights selection call.
- Claim IDs first appear in ticket 08. A scripted fake can't return run-time IDs such as UUIDs or row ids.
- **Fix:**
  - Use predictable IDs: `<branch>-<n>` in draft order.
  - Define JSON schemas for the Researcher's Claims, the Verdict and the selection reply.
  - Reuse Project 1's `chat_structured`, which uses JSON-schema output and returns `None` when parsing fails (`triage_agent/llm/client.py:199-228`).

**R3. The labelled-set row can't support the agreement check, the split or replay.** (all three: IR B6, ST B2, CD B1)
- Each row has one `label`. ADR-0005 says the human label wins, so writing it erases the model label that `agreement()` needs.
- `split` must keep the same share of not-supported Claims in each part, so it needs labels. But the export runs before any labels exist.
- There is no row `id`, yet ticket 13 keys eval replay by row.
- **Fix:**
  - Row fields: `id`, `claim`, `evidence`, `model_label`, `human_label`, `label` (the resolved value), `label_source`, `perturbed`, `split`.
  - `assign_split` runs after labelling and assigns only rows that have no split yet.
  - The Watcher audits from a separate file that holds no model labels.
- **Reuse:** Project 1's audit sampler (fixed seed, `label_missing.py:24-38`), `label_loop` (never shows the model label) and `label_agreement` (`run_eval.py:180-195`).

**R4. A replay miss can't make the run exit non-zero under the current rules.** (ST B1; IR M22)
- Ticket 10 says a replay key with no recording exits non-zero.
- Under ticket 05, a failed Researcher call fails only its branch, and the Report is still written. Under ticket 07, that means exit 0.
- **Fix:**
  - A replay miss aborts the whole run before any Report is written. It is exempt from branch isolation.
  - List every condition that produces no Report: an invalid Watch, the step limit, a replay miss, a store error.

**R5. One eval command can't reach three models through the per-role client.** (IR B7; ST M25; CD M17)
- `qwen3.5:9b` and `gemma4:12b` run on local Ollama, and the third model is hosted.
- Ticket 01 gives one base URL and key per role.
- **Fix:**
  - Add `client_for_model(spec)` in ticket 01.
  - `name` means Ollama; `provider:name` reads `<PROVIDER>_BASE_URL` and `<PROVIDER>_API_KEY`.

**R6. Nobody records the replay fixtures that the Seam 2 tests need.** (IR B5; ST M26)
- ADR-0014 rules out hand-written scripts, so each fixture has to come from a live run:
  - ticket 10 needs Ollama, Tavily and a network connection;
  - ticket 13 also needs a paid hosted model.
- The eval CLI has no `--record` or `--replay` flag.
- **Fix:**
  - Make recording a named Watcher step. Fix the fixture directory, the Watch file and the `--end-date`.
  - Specify the on-disk layout and how a key becomes a filename.
  - Add `--record DIR | --replay DIR` to `eval critic`.

**R7. Ticket 01 says "copy Project 1's client" but gives no path and no list of what to keep.** (IR B4; ST M1, M2; CD M2, M4)
- `client.py` imports `config.py` (settings and the price table) and `answers.py` (the subagent backend).
- **Fix:** give the absolute paths and decide what to keep.
  - **Keep:**
    - `chat_structured`;
    - `thinking=False`, which sends `reasoning_effort="none"` (ADR-0011; Project 1's ADR 0003 explains why);
    - the price table;
    - the timeouts and retries;
    - the test fakes `make_response` and `fake_client`, extended with `tool_calls`.
  - **Drop:** `embed()`, the `LLM_BACKEND=subagent` path and `answers.py`.
  - **Names:** the package is `research_agent` and the console script is `research-agent`.

## Majors

### Cross-cutting

- **R8. No ticket lists its files.** (IR B1; CD M20) The standard asks for file lists, but the to-tickets template deliberately leaves paths out.
  - **Narrowed fix:** name only the anchor paths (package, client module, CLI entry, store module) in Interfaces. Leave out per-ticket file lists, which go stale.
- **R9. Dependencies are undecided.** (IR M2; CD M11, N26)
  - **Fix:** declare these, with minimum versions taken from Project 1:
    - `openai>=3.66.0`;
    - `langgraph>=1.2.25`;
    - `pydantic>=2.14.4`;
    - `fastmcp>=4.2.7` (ticket 11 only);
    - `httpx>=0.29.0`, declared directly. It otherwise arrives only through langgraph, and openai 3.66 uses `httpx2`.
  - Use argparse for the CLI, as Project 1 does.
  - Convert HTML to text with stdlib `html.parser`.
- **R10. Nothing loads `.env`.** (IR M1; ST M3; CD M21)
  - **Fix:**
    - Load it through the Makefile with `uv run --env-file .env`, as Project 1 does, and add a `.env.example`.
    - Reword "secrets only in `.env`" as "read from environment variables, which `.env` may set".
- **R11. Blocking edges are missing.** (IR M16, M25)
  - 04 ← 03: the revise loop changes what a rejected Claim does.
  - 07 ← 06: the store records budget usage.
  - 09 ← 08: Discovery Claims can become Highlights.
  - 10 ← 06, 09: both change the recorded call sequence.
- **R12. Ticket 02 is too large for one fresh context.** (IR M11)
  - **Fix:** split it into two tickets:
    - **02a:** Watch model, CLI, Releases adapter, window filter, ports and fakes.
    - **02b:** graph, guard, Critic and Report rendering.
- **R13. The Report layout is never pinned.** (IR M9) Testers will check exact strings: "Dropped", "Failed", "Budget hit", "Uncovered Releases", "Highlights", "Found this week".
  - **Fix:** put one rendered example Report in Interfaces.
- **R14. "Verdict" and "guard rejection" are mixed up, and "draft" is undefined.** (ST M19)
  - **Fix:** a guard rejection is not a Verdict. It is stored as a rejection with rejected-by = guard. A draft is every version of a Claim before its first Critic check.

### Thin run (02, 03)

- **R15. The window end time and Releases paging are unspecified.** (IR M4, M5; ST M5; CD M6)
  - **Fix:**
    - The window ends at 00:00 UTC on the day after `end_date`. The default `end_date` is today's UTC date.
    - Fetch 100 Releases per page and keep paging until a page reaches the window start.
  - **Reuse:** Project 1's `GitHub` class (`data/github.py:83-128`), with two changes: the token becomes optional, and the rate-limit wait gets a cap.
- **R16. The Evidence normalisation rules are not listed.** (IR M6; CD M5; ST)
  - **Fix:**
    - List the character mapping.
    - Matching ignores case.
    - Normalise both texts, then check that the Evidence is a substring of the Source text.
    - Name `normalise`, `evidence_found` and `in_window` as directly tested functions.
  - **Reuse:** `text.quoted_in` and `_norm` from Project 1.
- **R17. The graph's shape, state merging, step limit and failed-run output are undefined.** (IR M7; ST M6; CD M7, M8)
  - **Fix:**
    - Each branch is a subgraph started by `Send`. Built this way from ticket 02, ticket 05 needs no rebuild.
    - Claims, failures and usage use `Annotated[list, operator.add]`. CD verified that a plain key raises `InvalidUpdateError` when parallel branches write to it.
    - Set the step limit with Project 1's `recursion_limit_for()` pattern.
    - `GraphRecursionError` means no Report and a non-zero exit.
    - Catch errors inside the node, not with `error_handler`.
- **R18. Watch validation is not strict enough, and its keys are defined too late.** (IR M8)
  - **Fix:**
    - Define the full `[budget]` model in ticket 02: parsed there, enforced from ticket 06.
    - Forbid unknown keys.
    - Give patterns for `name` (safe to use as a directory name) and `seeds`.
- **R19. A manual live check sits in a ready-for-agent ticket.** (IR M10; ST M8; CD N27)
  - **Fix:**
    - The builder's item: log `guard_rejected=<n>` per branch.
    - The live run becomes a Watcher step after merge, using Project 1's opt-in `ollama` pytest marker.
- **R20. Context length.** (ST M7; CD M10; IR N2)
  - **Fix:**
    - `<ROLE>_CONTEXT_LENGTH` defaults to 4096.
    - The README says it must match `OLLAMA_CONTEXT_LENGTH`.
    - Test the warning at client level, not through Seam 1.
  - Unverified: whether Ollama's reported `prompt_tokens` is counted after the cut. If it is, the warning may never fire. Find out on the live run.
- **R21. How a revision works is undefined.** (IR M12; ST M9) The ticket doesn't say:
  - what the Researcher receives: the Claim and the reason, or its earlier conversation;
  - whether each rejected Claim gets its own call or they are batched per round;
  - whether a revised Claim keeps its ID;
  - how the Researcher withdraws a Claim;
  - whether the Dropped line shows rejected-by.

### Fetch and branches (04, 05, 06)

- **R22. Fetch has no text limit, no HTML-to-text rule and no address checks on redirects.** (IR M13, M14; ST M11, M12; CD M12)
  - **Fix:**
    - Set a character limit.
    - Resolve the host name and refuse it unless every address `is_global`.
    - Re-check each redirect, and allow at most 3.
    - Test this on the real adapter with a mocked transport.
  - **Reuse:** `clean_body(max_chars)` from Project 1.
- **R23. The guard's scope and URL matching are undefined.** (ST M10; IR M15)
  - **Fix:**
    - Evidence must come from a page shown **in this branch**.
    - The Source URL is the final URL after redirects, without its fragment or trailing slash.
    - A linked-page Claim that names a tag outside this Seed's window is rejected.
- **R24. Where the Releases fetch runs, and how failures show.** (IR M17, M18; ST M13, M15; CD N24)
  - **Fix:**
    - Fetch Releases before fan-out. A failed fetch gets a "Failed" line and is left out of `split_budget`.
    - The error kind is `type(exc).__name__`, as in Project 1.
    - A failed Discovery branch also gets a "Failed" line.
    - A Release is covered when a supported Claim names it as its Release.
- **R25. Queued Ollama requests can time out.** (CD M9)
  - Ollama answers one request at a time, so branches queue.
  - Project 1's client defaults to a 120 s timeout with 2 SDK retries. Behind 5–6 queued branches, a Researcher call can time out and fail its branch.
  - **Fix:** set per-role timeouts, and measure the queueing on the first live run.
  - Unverified: whether Ollama holds queued requests open.
- **R26. Several budget rules are open.** (IR M19, M20; ST M16, M17; CD M13)
  - **Fix:**
    - The token cap counts input plus output tokens.
    - The cap is checked before each call, so a run can go over by at most one call. This is Project 1's ADR 0010 pattern (`build.py:148-181`, with tests).
    - Reaching a share makes the next tool call return an error that tells the Researcher to write its Claims now.
    - A negative remainder is an invalid Watch.
    - `split_budget` returns a Discovery entry from ticket 06 onward.

### Store, Highlights, Discovery (07, 08, 09)

- **R27. No store schema, write order or test path.** (IR M21; ST M18; CD M14)
  - **Fix:** give the order: write a temp file, swap the rows in one transaction, `os.replace` the file, then commit. Discovery Claims have no Release, so that column allows empty values.
  - `run_watch` takes `store` and `reports_dir` as parameters.
  - **Reuse:** Project 1's `connect()` and its upsert pattern.
- **R28. Highlights and summary edge cases.** (ST M20; IR M23)
  - **Fix:**
    - Copy the text from run state, not from SQLite.
    - Code enforces the two-sentence limit and leaves out a longer summary.
    - A failed selection or summary call means that part is left out.
- **R29. The Discovery Seed filter has no matching rule.** (IR M24; ST M21)
  - **Fix:**
    - Filter out any URL whose prefix is `github.com/<owner>/<repo>`, ignoring case.
    - Use the verb "filter out", not "drop".
    - Filtered Claims are not listed under Dropped.

### Replay, MCP, evals (10–13)

- **R30. The replay keys are ambiguous.** (IR M26; ST M22, M23)
  - **Fix:**
    - The turn number counts per (branch, role).
    - Branch names are `owner/repo`, `discovery` and `merge`.
    - The Seam 2 test passes `--end-date`.
    - The library check becomes a short note by Claude before the ticket goes out, not a builder decision.
- **R31. The MCP tools' outputs are undefined.** (IR M27; CD M15)
  - **Fix:** specify return shapes, the unknown-Watch case and the matching rule (case-insensitive `LIKE`).
  - **Reuse:** Project 1's `mcp_server.py` patterns:
    - `mode=ro` URIs;
    - `ToolAnnotations(read_only_hint=True)`;
    - `mask_error_details=True`;
    - logs to stderr;
    - in-memory `Client(srv)` tests;
    - an explicit `RESEARCH_AGENT_DB` for the stdio child, whose environment is cleaned;
    - `test_tools_leave_the_store_untouched`.
- **R32. The export and sampling rules are undefined.** (IR M28; ST M24; CD M16)
  - **Fix:**
    - Sample size about 150, with at least 50 not supported (spec).
    - Include Discovery drafts.
    - Use a fixed seed.
    - With fewer than 15 rows in a class, take all of them and say so.
    - The how-to goes in `evals/README.md`.

### Eval outputs (13)

**R33. Eval outputs, and Critic parse failures.** (IR M29; ST M26–28; CD M18, M19)

- **Design bug: parse failures improve the score.**
  - In normal runs, a Critic reply that can't be parsed counts as "unsupported".
  - In the eval, a model that often fails to parse would then score the *lowest* false-accept rate.
  - **Fix:** keep `PARSE_FAIL` as its own outcome, count it as wrong, and report it, as Project 1 does (`metrics.py:6`).
- **The rest:**
  - Name the results path and format.
  - Below 27/30 agreement, the eval still writes the file, with `headline: null` and the reason, and exits 0.
  - `make eval` runs `eval critic` on holdout with the default models.
  - Results flag a Claude Critic (ADR-0005).
  - **Reuse:** `run_rows` (resumable), `holdout_blockers` and the results-file metadata (`meta.py`) from Project 1. ADR-0007 promised these, but no ticket names them.

## Nits (selected)

- **Empty suite (01 L9).** pytest exits with code 5 when it collects no tests, so the check fails. Verified on disk, `_pytest/config/__init__.py:127`. Ticket 01 adds tests anyway, so the wording just needs fixing.
- **Cost.** `est_cost_usd` is `None` for models with no known price. Sums must skip `None`, and the footer shows "n/a".
- **Highlights order.** It is unstated. Use the selection's order.
- **Empty "Found this week".** Show the section with "nothing found".
- **Token names.** Use `input_tokens` throughout, not "prompt tokens".
- **Tavily.** Set `max_results=5`.
- **Footer tokens.** Show them per role.
- **Glossary.** The Label entry says "by the user", but "user" is on the Watcher entry's avoid list. ADR-0005 says "the user" too.
- **"Headline".** Tickets 12 and 13 use it, and it clashes with the Highlights avoid list. Use "headline rate".
- **Overclaims to calibrate:**
  - 02 L3: "every line is a Claim";
  - 04 L3: "every page it cites is one it fetched";
  - 07 L3: "every run is stored";
  - 11 L3: "any MCP client".

## What was verified

**On disk in Project 1's venv** (LangGraph 1.2.25, fastmcp 4.2.7, openai 3.66.0):
- The default step limit is 10007.
- When one parallel task fails, LangGraph cancels the others and re-raises the error.
- `error_handler=` exists.
- Writing a plain key from parallel branches raises `InvalidUpdateError`.
- `add_node(timeout=)` works only for async nodes.
- fastmcp's stdio transport cleans the child process's environment.
- pytest exits with code 5 when it collects no tests.

**Against the docs earlier on 2026-12-09, through Context7:** Ollama's default context (4096 tokens, with the middle cut out) and `OLLAMA_NUM_PARALLEL=1`.

**Not verified:**
- Tavily's response shape.
- The GitHub Releases fields.
- Whether `reasoning_effort="none"` is accepted by hosted models and by gemma4.
- Whether uv loads `.env` on its own.

## Raw reports

The three reviewer reports are in this session's transcript. Their content is merged into the findings above; each finding names the reviewer it came from.

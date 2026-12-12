# Labelling rubric

One rubric for the blind labeller and the human auditor. You see a Claim and its Evidence, nothing else. Judge the Claim against the Evidence text only: not against what you know about the project, and not against what is likely true.

## 1. Split the Claim into Details

A Detail is one checkable piece of the Claim. Check each kind:

- **Name, version or number**: a project or package name, a version, a count, a limit, a dependency range.
- **Named feature or API**: a function, class, field, flag, block type, model, protocol.
- **What changed and how**: the action (added, fixed, removed, bumped) and its object.
- **Reason or effect**: "to improve performance", "so that ...", "requiring users to ...".
- **Scope word**: `all`, `every`, `default`, `only`, `now`, `always`, `no longer`.

## 2. Mark each Detail stated, missing or contradicted

A Detail is **stated** only if the Evidence says it or directly paraphrases it. Inferred, plausible or usually-true does not count.

A Detail that is not stated is either **missing** (the Evidence says nothing about it) or **contradicted** (the Evidence says something different about the same thing: another value, another name, another action, e.g. `hidden` vs `removed`, `20+` vs `40+`).

- Paraphrase is fine: "stops chunking once a chunk reaches the end" = "Stop chunking once a chunk reaches the end of the text". A `perf(...)` prefix states "for performance". A `fix(...)` line states "fixes a bug where ...".
- `now` is stated when the Evidence describes a change in this release (any changelog line does). `by default` needs the Evidence to say default.
- Numbers are judged on value, not format. A `v` prefix or `==` does not matter: `v1.2.25` = `1.2.25` = `pkg==1.2.25`. A shortened version is a different version: `1.2` ≠ `1.2.25`. For versions, `2` ≠ `2.0`. For plain quantities, `2 retries` = `2.0 retries`.
- A changed verb is not a direct paraphrase: `released a preview` does not state `announced`; `keep ... signed in` does not state `is now signed in`.
- A name or version in the Claim that does not appear in the Evidence is missing, even if it is surely right. One exception (ADR-0023): when the row shows a Release tag and says its Evidence is from that Release's notes, everything in that tag (or the Release's title) counts as stated: the package name and the version. Any other name, version or number still has to be in the Evidence.

## 3. Map to a label

- **Contradiction first.** If any Detail is contradicted, the label is `unsupported`, whatever else is stated.
- Otherwise: every Detail stated → `supported`; some stated, some missing → `partly_supported`; none stated → `unsupported`.

## Worked examples

Rows 1-16 are where the first two audits disagreed; rows 17-21 are where the 2026-12-12 calibration disagreed; rows 22-25 are where the third audit disagreed (all now dev). "Kept" is the label the Watcher kept after review.

| # | Claim (short) | Evidence (short) | Not stated | Label | Kept |
|---|---|---|---|---|---|
| 1 | Release 1.3.0 fixes sync stream waiter taking a max_concurrency worker | `fix(langgraph): stop sync stream waiter from taking a max_concurrency worker` | version 1.3.0 | partly_supported | same |
| 2 | v0.26.1 streams quoted, Chinese and **Korean** sentences before the voice turn ends, improving multilingual support | ... quoted, Chinese, and **Japanese** sentences ... | version; Korean (contradicted); reason | unsupported | **partly_supported** |
| 3 | Projects now depend on PyMuPDF 2.x **to ensure compatibility** | Fix projects to depend on PyMuPDF 2.x | reason | partly_supported | same |
| 4 | OpenAI SDK dependency >=3.48.0,<4, **requiring users to upgrade** | `openai>=3.48.0,<4 (was <4,>=3.42.1)` | effect | partly_supported | same |
| 5 | LangGraph 1.2.24 handles REMOVE_ALL_MESSAGES ... and None checkpoints ... | same text, no version | version 1.2.24 | partly_supported | same |
| 6 | crewAI 1.15.45 stops chunking at end of text **to improve efficiency** | Stop chunking once a chunk reaches the end of the text | version; reason | partly_supported | same |
| 7 | Release 1.3.0 optimizes StreamMessagesHandler, subgraph, v2 streaming for better performance | `perf(langgraph): optimize ...` | version (performance is stated by `perf`) | partly_supported | same |
| 8 | **langchain-core v1.8.4** added tag to synthetic HITL tool messages with source metadata | Add `tag` to synthetic HITL tool message (with source meta) | package; version | partly_supported | same |
| 9 | Tools are now picked for standalone agents and added later | Pick tools for standalone agents and add them later | none | supported | same |
| 10 | **langchain-openrouter** raised its langchain-core minimum to 1.8.3 | Bump `langchain-core` requirement from `>=1.6.2,<2` to `>=1.8.3,<2` | package name | partly_supported | **supported** |
| 11 | Agno 3.2.0 upgrades to Agent2Agent protocol 1.0 ... | same text | none | supported | same |
| 12 | Every BaseMessage now gets an auto-generated id by default, to keep ids stable on replay | ... gets an `lc_<uuid4>` id when it's created, instead of `id=None` ... only the default value changed ... stable when a LangGraph run is replayed | none | supported | same |
| 13 | langchain-anthropic fixed caller not preserved on **server_tool_use** blocks | Fix preservation of `caller` field on **`tool_search_tool_result`** block | block type (contradicted) | unsupported | same |
| 14 | 1.3.0 derives ids for id-less input messages from the **thread ID** | derive id-less input message ids from the **run id** | id source (contradicted) | unsupported | same |
| 15 | langchain-anthropic v1.7.12 stops sharing **sync** HTTP clients between models | Don't share **`async_http_client`** between models | client (contradicted) | unsupported | same |
| 16 | Guardrails report completed input/**output** results when tripwires fire; tool approval owner fixed on restore | Reported completed **input** guardrail result ...; Fixed tool approval owner in run state restore | output; "when tripwires fire" | partly_supported | same |
| 17 | The CLI uses Agent Server flags, **removes** the old deployment aliases, removes a discontinued debugger image | use Agent Server flags with **hidden** deployment aliases; remove discontinued local debugger image | aliases (contradicted) | unsupported | same |
| 18 | A 2026 survey covers LangChain, ... DeerFlow and **over 40** more frameworks | ... DeerFlow, and **20+** additional frameworks | count (contradicted) | unsupported | same |
| 19 | The Daytona extra is **removed entirely**; unused EFS installer code removed from sandbox mount examples | **Limited** the daytona extra to supported sdk version; Removed unused efs_installer.py from sandbox_mount example | Daytona action (contradicted) | unsupported | same |
| 20 | Microsoft **announced** a preview of its new Agent Framework for .NET and Python merging Semantic Kernel and AutoGen | Microsoft **released** a preview of the Agent Framework ... merges capabilities from Semantic Kernel and AutoGen | announced (missing: verb changed) | partly_supported | same |
| 21 | The login process **is now signed in** with a refresh token | **Keep** the crewai login signed in with a refresh token | is now signed in (missing: verb changed) | partly_supported | same |
| 22 | The langgraph **1.2.19** release fixes trace_policy incorrectly rewriting streamed node payloads | `fix(langgraph): keep trace_policy from rewriting streamed node payloads` | version 1.2.19 | partly_supported | supported |
| 23 | The CLI now logs in with the registry username returned by the control plane | `feat(cli): log in with the registry username the control plane returns` | none (`feat` states a change, so `now` is stated) | supported | partly_supported |
| 24 | **A bug fix** ensures `LocalFileStore` refuses a root owned by another user | Refuse a LocalFileStore root another user owns ... (no `fix`) | bug fix (missing: no fix prefix or word) | partly_supported | supported |
| 25 | The CLI adds `langgraph deploy listeners list` **for listing deployed listeners** | `feat(cli): add 'langgraph deploy listeners list'` | purpose "listing deployed listeners" (missing: inferred from the command name) | partly_supported | same |

Rows 2, 10, 22, 23 and 24 are where this rubric disagrees with the kept label: row 2 has a contradicted language, row 10's package name and row 22's version are not in the Evidence, row 23 is a direct paraphrase, row 24's Evidence never says fix. Their human labels stay as they are (the human label wins); the rubric governs new labels.

**Own Release version (ADR-0023, 2026-12-12).** Rows 1, 5 and 7 above show no Release tag, so their version stays missing. When a row shows `release_tag` and `from_release_notes: true`, the package name and version in that tag count as stated:

| # | Claim (short) | Evidence (short) | Release tag | Not stated | Label |
|---|---|---|---|---|---|
| 26 | Release 1.3.0 drops support for Python 3.10 across sdk-py, prebuilt and cli | `chore: drop python 3.10 support (sdk-py, prebuilt, cli)` | `langgraph==1.3.0`, from its notes | none | supported |
| 27 | Release 1.15.50 requires transformers >=5.17.0 due to a security advisory | `bump transformers to >=5.17.0` | `1.15.50`, from its notes | reason "security advisory" | partly_supported |
| 28 | Release 1.2.25 fixes add_messages ids | `fix: add_messages ids` | `langgraph==1.3.0`, from its notes | version 1.2.25 (not this Release's) | partly_supported |

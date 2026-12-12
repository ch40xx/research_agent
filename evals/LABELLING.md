# Labelling rubric

One rubric for the blind labeller and the human auditor. You see a Claim and its Evidence, nothing else. Judge the Claim against the Evidence text only: not against what you know about the project, and not against what is likely true.

## 1. Split the Claim into Details

A Detail is one checkable piece of the Claim. Check each kind:

- **Name, version or number**: a project or package name, a version, a count, a limit, a dependency range.
- **Named feature or API**: a function, class, field, flag, block type, model, protocol.
- **What changed and how**: the action (added, fixed, removed, bumped) and its object.
- **Reason or effect**: "to improve performance", "so that ...", "requiring users to ...".
- **Scope word**: `all`, `every`, `default`, `only`, `now`, `always`, `no longer`.

## 2. Mark each Detail stated or not stated

A Detail is **stated** only if the Evidence says it or directly paraphrases it. Inferred, plausible or usually-true does not count. A Detail the Evidence contradicts is not stated.

- Paraphrase is fine: "stops chunking once a chunk reaches the end" = "Stop chunking once a chunk reaches the end of the text". A `perf(...)` prefix states "for performance". A `fix(...)` line states "fixes a bug where ...".
- `now` is stated when the Evidence describes a change in this release (any changelog line does). `by default` needs the Evidence to say default.
- Numbers are judged on value, not format. A `v` prefix or `==` does not matter: `v1.2.25` = `1.2.25` = `pkg==1.2.25`. A shortened version is a different version: `1.2` ≠ `1.2.25`. For versions, `2` ≠ `2.0`. For plain quantities, `2 retries` = `2.0 retries`.
- A name or version in the Claim that does not appear in the Evidence is not stated, even if it is surely right (e.g. the release's own version number when the Evidence is only the changelog line).

## 3. Map to a label

- **Core rule first.** The core Detail is what changed and how. If the core Detail is contradicted or missing, the label is `unsupported`, whatever else is stated.
- Otherwise: every Detail stated → `supported`; some stated → `partly_supported`; none → `unsupported`.

## Worked examples

From the 16 rows where the first two audits disagreed (now dev). "Kept" is the label the Watcher kept after review.

| # | Claim (short) | Evidence (short) | Not stated | Label | Kept |
|---|---|---|---|---|---|
| 1 | Release 1.3.0 fixes sync stream waiter taking a max_concurrency worker | `fix(langgraph): stop sync stream waiter from taking a max_concurrency worker` | version 1.3.0 | partly_supported | same |
| 2 | v0.26.1 streams quoted, Chinese and **Korean** sentences before the voice turn ends, improving multilingual support | ... quoted, Chinese, and **Japanese** sentences ... | version; Korean (contradicted); reason | partly_supported | same |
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
| 13 | langchain-anthropic fixed caller not preserved on **server_tool_use** blocks | Fix preservation of `caller` field on **`tool_search_tool_result`** block | core (wrong block) | unsupported | same |
| 14 | 1.3.0 derives ids for id-less input messages from the **thread ID** | derive id-less input message ids from the **run id** | core (wrong source) | unsupported | same |
| 15 | langchain-anthropic v1.7.12 stops sharing **sync** HTTP clients between models | Don't share **`async_http_client`** between models | core (wrong client) | unsupported | same |
| 16 | Guardrails report completed input/**output** results when tripwires fire; tool approval owner fixed on restore | Reported completed **input** guardrail result ...; Fixed tool approval owner in run state restore | output; "when tripwires fire" | partly_supported | same |

Row 10 is the one case where this rubric disagrees with the kept label: the package name is not in the Evidence. Its human label stays as it is (the human label wins); the rubric governs new labels.

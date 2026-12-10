## 01 skeleton-and-llm-client
- decision: own retries (SDK max_retries=0); semaphore wraps one HTTP attempt, backoff outside | why: timeout measures server work only | rejected: SDK built-in retries (sleep inside the call)
- decision: `provider:name` only when `<PROVIDER>_BASE_URL` set, else whole string is an Ollama name | why: `qwen3.5:9b` has a colon | rejected: always split on first colon
- decision: hosted models via client_for_model get context_length=None (shortcut: no overflow warning) | why: no per-provider context var in contract
- decision: semaphore size read once at import, not per client_for call | why: "client-wide" means one shared instance; per-call reads would mint separate semaphores | rejected: read-at-call (tester flagged; judged against spec)
- gotcha: ruff format rewrote spec.md code block → `.scratch` added to ruff extend-exclude
- gotcha: chat max_tokens 512 → 2048 (submit_claims would truncate at 512)
- open: malformed tool-call JSON raises json.JSONDecodeError out of chat() → decide in 02b
- interview q: why a semaphore in your own process instead of the server queue + SDK timeout?
- interview q: how do you tell a slow-server timeout from queueing behind your own calls?

## 02a watch-releases-and-ports
- decision: LLMClient.chat takes `schema` and sets `parsed`; chat_structured is a one-line wrapper | why: one parse path for port and client | rejected: parsing in the port (duplicates log + validation)
- decision: fakes in tests/fakes.py keyed (branch, role, turn) like replay keys | why: fake and future replayer share one key shape | rejected: mock with call-order scripting
- decision: GitHubWeb refuses a `next` link off api.github.com | why: token is a default client header, a foreign link would leak it | rejected: relying on httpx not following redirects
- shortcut: paging stops at first Release with published_at <= since, but GitHub sorts by created_at → a late-published Release from an old commit can be missed (web.py)
- gotcha: tester had to guess module paths → pinned in the 02a Contract; future tickets' Contracts should name modules
- open: reports/ not gitignored → user decides
- interview q: why stop paging on published_at when GitHub sorts releases by created_at, and what is the failure mode?
- interview q: why does `in_window` live in the core and not in the GitHub adapter?

## 02b thin-end-to-end-run
- decision: step limits tested against the real compiled graphs (limit N+1 passes, N fails) | why: LangGraph counts an extra input step, so a 3-node path needs 4 | rejected: hand-counted constant
- decision: Critic gets json.dumps({claim, evidence}) | why: a hostile Claim can't close its own delimiter | rejected: XML-style tags (closable from inside) — needs user sign-off
- decision: guard is spec-literal (NFKC before quote map, so ″ → two primes) | why: follow spec order | rejected: reordering steps — needs user sign-off
- decision: malformed tool-call JSON dropped in llm/client.py, logged llm_tool_call_malformed | why: single place the raw string is parsed | rejected: catching JSONDecodeError in the Researcher
- decision: a branch = one top-level node invoking a compiled subgraph, catching everything incl. step limit | why: a failed branch can't stall siblings | rejected: subgraph nested as a node
- gotcha: Failed footer belongs to ticket 05 → bb test strict-xfail, noted in ticket 05
- gotcha: tester committed a lint-failing test file → testers must run ruff before committing
- open: make smoke blocked on GITHUB_TOKEN (user's Watcher step); a branch dying in its own exception loses its usage records
- interview q: why does a Send branch write claims through Annotated[list, operator.add], and what happens with a plain key?
- interview q: why does the guard run before the Critic when the Critic only sees the Claim and its Evidence?
- fix round 1 (smoke found 0 Claims): prompt asked for "every Claim" → ~20 Claims × 130 tokens > max_tokens 2048; Ollama drops a truncated tool call (content "", tool_calls None, done_reason=length) → read as "no tool call"
- decision: cap output in the prompt (≤8 Claims, one per Release), keep max_tokens 2048 | why: raising max_tokens only moves the cliff | rejected: max_tokens 3072–4000 — needs user sign-off (caps coverage: 14 Releases → ≤8 covered)
- decision: client logs finish_reason + `llm_truncated` warning; ChatResult unchanged | rejected: finish_reason on the port (not needed yet)
- gotcha: smoke asserted only the heading, so 0 Claims passed → smoke now asserts n > 0
- gotcha: .env CONTEXT_LENGTH 4096 vs ollama server 8192
- interview q: why did a cut-off tool call look like "model didn't call the tool", and how do you tell them apart? (finish_reason=length)

## 03 revise-loop-drops
- decision: revise loop = conditional edge critic -> researcher, `round` + `messages` in branch state; BRANCH_STEPS derived from MAX_REVISIONS, pinned by a test | rejected: python for-loop inside one node (hides the cycle from langgraph and the recursion limit)
- decision: "dropped" provisional in the loop, final after round 2; empty submit_claims = withdraw all | rejected: separate "rejected" status; empty submit treated as no tool call
- decision: null/unknown id in a revision ignored (shortcut); researcher failure or no tool call in revision ends loop, claims stay dropped | rejected: revisions adding new claims (ticket 04)
- gotcha: bb 03 imports helpers from tests/blackbox/02b via sys.path, so 02b must stay in place
- interview q: why must a revised Claim go through the guard again, and why a graph cycle with a round counter instead of an unbounded retry?

## 04 researcher-fetch-and-search
- decision: 20-tool-call cap counted from `tool` messages already in the conversation | rejected: counter in branch state
- decision: fetch uses a second httpx client, follow_redirects=False, no default headers, each hop checked by hand | why: GitHub token is a default header on the first client | rejected: one shared client + event hook
- decision: requested and final URL both map to the page text in `pages` | rejected: final URL only
- gotcha: IPv4-mapped IPv6 (::ffff:127.0.0.1) must be unwrapped before is_global; test pins it
- gotcha: submit_claims in the same turn as fetch calls wins; the fetch calls are ignored, so no tool call is left unanswered
- gotcha: 02a bb test asserted NotImplementedError stubs → retired; bb 03 was unformatted at HEAD → formatted
- gotcha: httpx masks authorization in str(headers); read it with .get
- open: does the truncation marker count toward FETCH_MAX_CHARS? Tavily auth via header vs body is unspecified
- interview q: why check every redirect hop and every resolved address, and what does DNS rebinding still allow?
- interview q: why does a Claim citing a fetched page still need the Critic after the guard passes?

## 05 fan-out-isolation
- decision: branch wrapper streams the subgraph (stream_mode="values") and keeps the last state | why: invoke() loses everything on raise; a raise in a parallel superstep drops all siblings' updates | rejected: error_handler (ticket forbids), try/except in every node
- decision: "every Seed failed" = every Seed has a Failure; no-Release Seeds aren't failures | rejected: counting branches that ran
- gotcha: 02a bb test asserted no Failed footer, but its NoLLM now makes o/a fail → assert the Failed line instead
- interview q: why must a parallel LangGraph branch catch its own exceptions, and what does a transactional superstep mean for partial results?
- decision: all Seeds failed → RunResult(report_md=None), CLI builds the error from failures | rejected: raising NoReport (caller loses usage/failures), a message field on RunResult

## 06 budget-stop
- decision: hit recorded on a refused gather attempt, not when share is used up | why: says the Researcher wanted more than its share | rejected: hit when spent == share (flags branches that finished fine) — pending user sign-off
- decision: per-branch `spent` Counter + hits in branch state across revision rounds; each Send carries its own Share | why: ADR-0013 determinism | rejected: shared mutable meter
- decision: after a refusal only submit_claims is offered, one reminder, then drafting ends | why: stop condition for a model that ignores "budget reached" | rejected: flat tool-call cap (removed MAX_TOOL_CALLS)
- decision: Watch `revisions` now enforced; branch step limits derived via branch_steps()/branch_recursion_limit(); build_graph takes Budget (ruff B008 forbids Budget() default)
- decision: Cost line renders bare `n/a` (spec `$<cost or n/a>`) | rejected: `$n/a`
- gotcha: Ollama fakes carry 0 tokens → token test uses dataclasses.replace
- gotcha: bb 04 test_tool_loop_stops_after_20_calls deleted (asserted the removed cap)
- open: run.py sorts hits/failures by Seed order → ticket 09 must handle `discovery`
- fix round 1 (bb): per-tool counters let a searches hit leave fetch open in revision rounds → `_gather` refuses fetch/search once the branch has any hit
- interview q: why split the budget up front and evenly instead of a shared pool, and what does "over by at most one call" cost you?
- interview q: why is a per-tool counter the wrong invariant for a shared budget, and where must the "closed" flag live to survive the revise loop?

## 07 store-idempotent
- decision: temp file in same dir, os.replace inside `with conn:` (commit after replace) | why: any failure before commit rolls back, old file+rows stay; same dir keeps replace atomic | rejected: file after commit (failed write = rows with no Report), two-phase/journal (overkill)
- decision: delete-then-insert the run, ON DELETE CASCADE to claims/checks | why: re-run replaces all in one tx, no stale rows | rejected: upsert per claim (orphans when a re-run drafts fewer)
- decision: ClaimRecord.earlier: list[Draft] (user signed off 2026-12-10) | why: graph overwrote text per revision, so v1 was lost before the store | rejected: separate draft log the store reads
- gotcha: bb tests can't drive a successful CLI run offline until 10 (replay) → deferred CLI cases added to ticket 10
- for later: 11 search filters status='supported' (skips superseded); 12 first-version export reads version=1
- interview q: why does the re-run replace file and rows in one transaction, and what crash window is left? (os.replace done, commit not; a re-run of the same key repairs it)

## 08 highlights-summary
- decision: reused `judge()` with a synthetic ClaimRecord for the summary check | why: Critic call, verdict parsing, error-as-unsupported already exist | rejected: separate summary-check prompt/call
- decision: select by id, code copies text (ADR-0010) | why: LLM never retypes a Claim, no verbatim check needed | rejected: LLM quotes, code verifies
- decision: sentence count via `re.split(r"(?<=[.!?])\s+")` so "v1.2" doesn't split | rejected: counting punctuation
- interview q: why drop a failed summary but keep the three Claims? (Claims are code-copied checked text; only the summary is new model text)
- interview q: why selection+summary are plain code after the graph, not a node? (deterministic merge, no loop/parallelism, fixed 3 calls)

## 09 discovery-branch
- decision: filter Seed-repo Claims in the branch guard node, before the Critic | why: no Critic call or revision spent on a Claim that gets hidden; revised drafts re-filtered | rejected: filtering after merge in run.py
- decision: `guard_reason(..., discovery=True)` flag | why: page-shown + Evidence checks are shared | rejected: release_tag=None meaning Discovery (a tagless Seed Claim would skip the tag check)
- decision: discovery always sent, even when no Seed has Releases; sorted last in run.py hits/failures
- gotcha: Seed-repo rule is exactly `/` or end of URL; `github.com/o/r?tab=x` not filtered (shortcut: in guard.py)
- gotcha: always-on discovery forced edits to bb 02b/05/06/07 fakes; tester audited them against spec, all ok (bb 06 Cost line assumes discovery makes exactly 1 call: brittle)
- gotcha: RUN_STEPS unchanged (discovery shares the Seeds' superstep)
- open: `filtered=<k>` log line not pinned in the Contract, untested by bb
- for 10: replay keys `discovery|researcher|n`, `discovery|critic|n`; Discovery prompt never run against live Ollama/Tavily
- interview q: why is discovery a parallel Send branch with its own share instead of a node after the merge? (failure isolation; its budget hit can't starve Seeds; ADR-0009/0013)

## 10 record-replay
- decision: ReplayMiss subclasses BaseException | why: graph.py, agents.judge, highlights.py catch Exception, so a miss would turn into a branch failure or an "unsupported" verdict | rejected: re-raise at 6 `except Exception` sites (a new site silently reintroduces the bug)
- decision: per-(branch, role) lock-guarded Counter; recorder rewrites JSON after every call | why: branches run in threads; a crashed record run keeps its tape | rejected: write once at exit
- decision: `parsed` stored as JSON, re-validated against the call's schema on replay; LLM errors replay as an Exception subclass with the recorded class name | why: replay tests parsing of real output; Failure.kind reads as live | rejected: pickling ChatResult, one generic ReplayedError
- gotcha: fixture watch.toml sets discovery 1 search / 2 fetches (defaults 3/8 exceed the ticket's 2/4 total budget)
- gotcha: record run with a non-WebError web exception leaves that key unrecorded
- open: spec pins keys and error shape, not value shapes in llm.json/web.json or `<since>` text (internal format, recorder and replayer agree; bb tests guessed dataclass-as-JSON and passed)
- open: spec silent on replayed LLM error recreating its class (built: yes, by name)
- interview q: why key on (branch, role, turn), not a request hash? (prompt edits don't break tapes; cost: replay serves stale output, tests plumbing not prompt quality)
- interview q: why does a missing replay key abort the run when a normal LLM error fails only its branch? (a miss means the tape no longer matches the run; carrying on would silently test a different run)

## 11 mcp-server
- decision: stopped on spec-gap (list_watches needs topic, store had none) instead of adding a column | user picked A: runs.topic + ALTER guard in connect | rejected: drop topic from contract; server reads Watch TOMLs
- decision: search_claims filters `claims.status='supported'` alone (superseded/dropped/withdrawn/filtered all have other statuses) | rejected: matching claim text inside report_md
- decision: read-only server can't ALTER, so a pre-topic store lists `topic: null` (PRAGMA table_info check) | rejected: writable connection just to migrate
- decision: `instr(lower(..), lower(?))` not LIKE, so `%`/`_` match literally | rejected: LIKE ... ESCAPE
- non-obvious: with mask_error_details=True only ToolError text reaches the client
- bb gap: in-memory Client, NULL-topic rule and ALTER guard not reachable from the contract; covered by unit tests in tests/test_mcp_server.py
- interview q: a read API's contract needs a field the write path never stored: migrate, loosen the contract, or join an outside source?
- interview q: read-only server on an older schema: fail, degrade, or require a migrate step?

## 12 labelled-set
- decision: pydantic Row with extra=forbid + atomic tmp+os.replace rewrites | why: set is hand- and subagent-edited; typos/crashes must not drop labels | rejected: plain dicts (misspelt fields silently lost)
- decision: audit sample picked by model_label, file omits model_label | why: blind human labels and a 15/15 balance | rejected: sampling by resolved label (leaks human labels back in)
- decision: export refuses existing --out | why: re-export would wipe labels
- bb gap: Discovery claims in export not reachable (bb fakes find nothing); export query has no branch filter, so they are included
- interview q: why binary agreement (partly = not supported), and why stratify the split per label instead of random?

## 17 revision-valid-tags
- decision: revision_turn(rejected, releases=()) adds a "- tag (title)" block only when releases is non-empty and a rejected Claim has last_reason == TAG_NOT_IN_WINDOW | why: no-tag-rejection content stays byte-identical; Discovery (releases=[]) needs no special case | rejected: branch flag or a separate prompt builder
- decision: compare against guard.TAG_NOT_IN_WINDOW, not the reason text | why: a reason-string change breaks tests loudly
- bb gap: Discovery e2e not reachable (fake Discovery drafts no Claims); covered by the default releases=()
- shortcut-ish: empty Release title renders "v2 ()"; harmless
- interview q: why hand the retry the valid options instead of only the rejection reason? (a bare "not in window" gives no way to self-correct; a deterministic guard should also hand over what's needed to pass it)

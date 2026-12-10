# Progress

## Current milestone
Watch v1 — `/cycle` on branch `cycle/watch-v1`. Live status: `.cycle/STATUS.md`.

## Milestones
<!-- Filled in during kickoff from docs/ROADMAP.md -->

## Done

## Next

## Open questions / pending decisions
- ~~Build process for Watch v1~~: resolved on 2026-12-09. `CLAUDE.md` "How we work" now describes master/worker through `/cycle`, with Claude explaining new concepts before it sends out a ticket that uses them.
- Watch v1 handoff (2026-12-09): 03 green first try (166 unit, 1 xfail owned by ticket 05; 9 bb tests). Commits `c4607d0` (build), `0325ffc` (bb). Next: send 04 (researcher fetch+search) after the user says OK, explaining anything new first. Open from 03: what rejected_by/last_reason hold on a withdrawn Claim (spec silent, untested); sign off that revisions cannot add Claims.
- Watch v1 handoff (2026-12-09): 04 green (204 unit, 1 xfail owned by 05; 38 bb tests). Commits `cead47c` (build), `b01bc8e` (bb). Next: 05 (fan-out and failure isolation) after the user's OK; explain anything new first. Open from 04: does the truncation marker count toward FETCH_MAX_CHARS. .env context lengths set to 8192 (2026-12-09).
- Record/replay library check: done. No library: VCR.py works at the HTTP level and stores requests, which conflicts with ADR-0014.
- ~~Malformed tool-call JSON~~: resolved on 2026-12-09. Treated like a reply with no tool call (one reminder, then end drafting). Added to ticket 02b.
- ~~reports/ gitignore~~: done 2026-12-09 (`9868ff1`).
- ~~02b choices~~: signed off by the user 2026-12-09.
- Watcher step (02b), done 2026-12-09: the first smoke run gave 0 Claims (Researcher reply cut off at max_tokens; Ollama drops a truncated tool call). Fixed in `338ca9d`. Re-run: `guard_rejected=0 of 8`; the context warning did not fire (~3.8k input on an 8192 server). `.env` RESEARCHER_/CRITIC_CONTEXT_LENGTH now 8192 (done 2026-12-09).
- ~~≤8 Claims per Seed cap~~: revisited after 06 on 2026-12-10, kept (output-length cap, unrelated to budget).
- Watch v1 handoff (2026-12-09): 05 green (248 unit; 16 bb tests). Commits `dc5abf3` (build), `9868ff1` (stale 02a fix + gitignore), `cc61f96`/`674f632` (bb). Next: 06 (budget and stop conditions) after the user's OK; explain anything new first. NoReport resolved: all-failed returns report_md=None (user, `57f5310`). 05 sign-off done 2026-12-09: failed-branch Seed renders like a no-Claims Seed; its Releases count as Uncovered (user).
- Watch v1 handoff (2026-12-09): 06 green (294 unit; 19 bb tests), 1 fix round (any hit now blocks both fetch and search). Commits `2e108a0` (build), `1dcc118` (bb), `e172608` (fix). Next: 07 (store and idempotent rerun) after the user's OK; explain anything new first. Open from 06: sign off "Budget hit = refused attempt, not share used up". Ticket 09 must handle `discovery` in run.py hit/failure sorting.
- ~~Open sign-offs from 03/04/06~~: closed by the user 2026-12-10, all as built and now in spec.md: Budget hit = refused fetch/search; revisions cannot add Claims; withdrawn Claim keeps last_reason/rejected_by of the check that sent it back (pinned `95bc350`, 295 unit green); truncation marker appended after FETCH_MAX_CHARS.
- Watch v1 handoff (2026-12-10): 07 green (316 unit+bb; 14 bb tests), 0 fix rounds, 1 lint fix. Commits `3d649ae` (build), `64337d1` (bb), `6c0094c` (lint). User signed off `ClaimRecord.earlier` (superseded drafts, now in spec). The CLI end-to-end bb cases wait for replay and are listed in ticket 10. Next: 08 (highlights and summary) after the user's OK; explain anything new first. For 11: filter status='supported'. For 12: read version=1.
- Watch v1 handoff (2026-12-10): 08 green (348 unit+bb; 14 bb tests), 0 fix rounds. Commits `85e3000` (build), `12e0c00` (bb). Summary check reuses `judge()` with the 3 Claims as Evidence. Replay keys for 10: `merge|researcher|1` (selection), `merge|researcher|2` (summary), `merge|critic|1`. Not exercised: `Selection` strict schema against live Ollama. Discovery Claims can be Highlights (user, 2026-12-10, in spec). Next: 09 (discovery branch) after the user's OK; explain anything new first.
- Watch v1 handoff (2026-12-10): 09 green (365 unit+bb by builder; 15 bb tests in 09), 0 fix rounds. Commits `cd174dd` (build), `0b0117f` (bb). Discovery is always on, so the builder edited bb 02b/05/06/07 fakes; the tester judged every edit spec-valid. Replay keys for 10: `discovery|researcher|n`, `discovery|critic|n`. Open: `filtered=<k>` log format is not pinned in the spec (minor); `?query` Seed URLs are not filtered (shortcut). Next: 10 (record/replay) after the user's OK; explain anything new first.
- Watch v1 handoff (2026-12-10): 10 green (389 unit + 21 bb in 10; Seam 2 skips until fixture exists), 0 fix rounds. Commits `5e48111` (build), `c3ae6f0` (bb). ReplayMiss subclasses BaseException to get past `except Exception` branch isolation: signed off by the user 2026-12-10, in spec. Watcher step: `make record-fixture` (Ollama + TAVILY_API_KEY), commit tests/fixtures/replay/thin, re-run Seam 2; that is also the first live Discovery smoke. README still lacks --record/--replay (do before PR). Open: value shapes in llm.json/web.json unpinned in spec (internal format); non-WebError during record leaves key unrecorded. Next: 11 (read-only MCP server) after the user's OK; explain anything new first.
- Watch v1 handoff (2026-12-10): 12 green (457 unit; 16 bb tests), 0 fix rounds, 1 lint fix. Commits `80c349f` (build), `8dd0597` (bb), `2bd1b01` (lint). New: `labels.py`, `export` + `labels split|audit|agree`, `evals/README.md` how-to. Signed off by the user 2026-12-10, now in spec: label strings supported/partly_supported/unsupported; split refuses unlabelled rows, partly_supported is its own stratum; passed needs total==30; disagreements = list of ids; export refuses existing --out. Next: 13 (evals), blocked on D10 eval model.
- D10 picked 2026-12-10: `openrouter:meta/muse-ember-1.1:free` (free, Meta family, strict schema). User adds OPENROUTER_BASE_URL/API_KEY to .env.
- Watch v1 handoff (2026-12-10): first live recording (`make record-fixture`) found a bug: Researcher used the GitHub release title (`langgraph==1.2.25`) as the tag, the guard rejected all 3 Claims, the Release showed Uncovered. Ticket 14 (user OK): guard also accepts a unique non-empty title and stores the real tag. Green (493 unit; 8 bb tests), 0 fix rounds. Commits `ccbad1c` (spec+ticket), `b2b355a` (build), bb next commit. 13 build committed `e63d4bd`, bb tester not run yet. Next: user re-runs `make record-fixture`, Claude checks the report and commits tests/fixtures/replay/thin. Open (minor): Discovery writes about Seed projects via third-party blogs (URL filter only); it can reach Highlights.
- Watch v1 (2026-12-10): fixture re-recorded after 14 (24 llm / 6 web keys, no errors, no secrets); 1.2.25 now covered with 3 Claims; Seam 2 passes (31 in test_replay + bb 10). README updated (`6537b70`): replay, mcp, cron, tag-or-title. Gap found: Makefile lacks `eval`/`record-eval-fixture` from ticket 13. Next: 13 bb result, then 13 fix round, README eval section, `make record-eval-fixture`, `make eval`.

## Comfortable with
Python, PyTorch, Hugging Face, git, Docker basics, Linux/shell

## Introduced, not yet solid
- Watch v1 handoff (2026-12-10): 11 green (427 unit; 13 bb tests), 0 fix rounds, 1 spec-gap. Commits `9ab721d` (spec: runs.topic, user picked A), `1e50621` (build), `98b3922` (bb). fastmcp added. A store from before 11 lists `topic: null` until its next run migrates it. README still needs `research-agent mcp` plus --record/--replay (do before PR). Next: 12 (labelled-set export and audit) after the user's OK; explain anything new first.

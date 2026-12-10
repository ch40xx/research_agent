# watch-v1: status (updated 02:25)
01  skeleton+llm-client    ✅ green     13 bb tests
02a watch-releases-ports   ✅ green     33 bb tests
02b thin-e2e-run           ✅ green     31 bb + smoke (guard_rejected=0 of 8), 1 fix round
03  revise-loop-drops      ✅ green     9 bb tests, 0 fix rounds
04  fetch-and-search       ✅ green     38 bb tests, 0 fix rounds (2 stale tests fixed)
05  fan-out-isolation      ✅ green     16 bb tests, 1 fix round (report_md=None)
06  budget-stop            ✅ green     19 bb tests, 1 fix round (any hit blocks both tools)
07  store-idempotent       ✅ green     14 bb tests, 0 fix rounds (1 lint fix)
08  highlights-summary     ✅ green     14 bb tests, 0 fix rounds
09  discovery-branch       ✅ green     15 bb tests, 0 fix rounds
10  record-replay          ✅ green     21 bb tests, 0 fix rounds (Seam 2 skips until fixture recorded)
11  mcp-server             ✅ green     13 bb tests, 0 fix rounds (1 spec-gap: runs.topic, user picked A)
12  labelled-set           ✅ green     16 bb tests, 0 fix rounds (1 lint fix)
13  evals                  🔨 building  D10 = openrouter:meta/muse-ember-1.1:free
14  release-title-as-tag   ✅ green     8 bb tests, 0 fix rounds (bug from first live recording)

## breaking now
- none
## needs you
- 13 blackbox tester (build committed `e63d4bd`)
- 14 watcher step: re-run `make record-fixture` (old tape predates the title fix), then Claude checks report + commits fixture

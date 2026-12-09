# watch-v1: status (updated 00:28)
01  skeleton+llm-client    ✅ green     13 bb tests
02a watch-releases-ports   ✅ green     33 bb tests
02b thin-e2e-run           ✅ green     31 bb + smoke (guard_rejected=0 of 8), 1 fix round
03  revise-loop-drops      ✅ green     9 bb tests, 0 fix rounds
04  fetch-and-search       ✅ green     38 bb tests, 0 fix rounds (2 stale tests fixed)
05  fan-out-isolation      ✅ green     16 bb tests, 1 fix round (report_md=None)
06  budget-stop            ✅ green     19 bb tests, 1 fix round (any hit blocks both tools)
07  store-idempotent       ✅ green     14 bb tests, 0 fix rounds (1 lint fix)
08  highlights-summary     ✅ green     14 bb tests, 0 fix rounds
09  discovery-branch       ⏳ queued
10  record-replay          ⏳ queued    lib check done: no lib (vcrpy is HTTP-level)
11  mcp-server             ⏳ queued
12  labelled-set           ⏳ queued
13  evals                  ⛔ blocked   needs D10 eval model (user)

## breaking now
- none
## needs you
- D10 eval model still due before 13
- before 09: may Discovery Claims be Highlights? (spec silent; built: yes)

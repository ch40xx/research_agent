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
10  record-replay          ✅ green     21 bb tests, 0 fix rounds (Seam 2 passes on recorded fixture)
11  mcp-server             ✅ green     13 bb tests, 0 fix rounds (1 spec-gap: runs.topic, user picked A)
12  labelled-set           ✅ green     16 bb tests, 0 fix rounds (1 lint fix)
13  evals                  ✅ green     15 bb tests, 1 fix round (Makefile eval targets)
14  release-title-as-tag   ✅ green     8 bb tests, 0 fix rounds (bug from first live recording)
15  hosted-reasoning       ✅ green     5 bb tests, 0 fix rounds (D10 rejects reasoning_effort=none)

## breaking now
- none
## needs you
- build the labelled set: backfill 3-4 real weeks of agent-frameworks, export, perturb+label subagents, split, your 30-row audit, then `make eval`
- `make record-eval-fixture` (Ollama with qwen3.5:9b + gemma4:12b, OPENROUTER_*), delete the results file it writes, commit tests/fixtures/replay/eval

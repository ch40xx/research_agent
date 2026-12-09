# watch-v1: status (updated 23:07)
01  skeleton+llm-client    ✅ green     13 bb tests
02a watch-releases-ports   ✅ green     33 bb tests
02b thin-e2e-run           ✅ green     31 bb + smoke (guard_rejected=0 of 8), 1 fix round
03  revise-loop-drops      ✅ green     9 bb tests, 0 fix rounds
04  fetch-and-search       ✅ green     38 bb tests, 0 fix rounds (2 stale tests fixed)
05  fan-out-isolation      ⏳ queued
06  budget-stop            ⏳ queued
07  store-idempotent       ⏳ queued
08  highlights-summary     ⏳ queued
09  discovery-branch       ⏳ queued
10  record-replay          ⏳ queued    lib check done: no lib (vcrpy is HTTP-level)
11  mcp-server             ⏳ queued
12  labelled-set           ⏳ queued
13  evals                  ⛔ blocked   needs D10 eval model (user)

## breaking now
- none
## needs you
- reports/ gitignore? (02a flag)
- 02b sign-off: Critic JSON delimiter; guard spec-literal (″ → two primes); ≤8 Claims per Seed cap
- .env CONTEXT_LENGTH=4096 but ollama runs 8192 → set them equal
- 03 spec-gap: what rejected_by/last_reason hold on a withdrawn Claim (untested)
- 03 sign-off: revisions cannot add new Claims (null/unknown id ignored, shortcut)
- 04 spec-gap: does the "[... truncated ...]" marker count toward FETCH_MAX_CHARS? (now: no, 100→119)
- 04: raise CONTEXT_LENGTH before first live fetch run (~3k tok/page)

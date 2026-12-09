# watch-v1: status (updated 22:38)
01  skeleton+llm-client    ✅ green     13 bb tests
02a watch-releases-ports   ✅ green     33 bb tests
02b thin-e2e-run           ✅ green     31 bb tests + 1 xfail (footer → 05)
03  revise-loop-drops      ⏳ queued
04  fetch-and-search       ⏳ queued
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
- 02b sign-off: Critic JSON delimiter; guard spec-literal (″ → two primes)
- 02b Watcher step: GITHUB_TOKEN in .env, then make smoke

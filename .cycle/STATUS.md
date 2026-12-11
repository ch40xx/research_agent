# critic-details: status (updated 2026-12-11)
01 verdict-rule          ✅ green     38 bb tests, 0 fix rounds
02 run-critic-details    ✅ green     19 bb tests, 0 fix rounds, 1 spec-gap (evals shim)
03 eval-verdict-rule     ✅ green     5 bb tests, 0 fix rounds

## breaking now
- none
## needs you
- Ship gate step 2: dev runs (Watcher)
- minor: replay with non-null but invalid `parsed` aborts the eval (exit 1) instead of PARSE_FAILURE; unpinned

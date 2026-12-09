# 05: Failure isolation, no-Release Seeds and release coverage

**What to build:** When one Seed fails, the others still report, and the footer names the failure. A failure never looks like a quiet week. A Seed with no Releases says so. Code computes release coverage and lists the uncovered Releases. Spec: Graph > Failure, Report, Store (coverage); Interfaces > When no Report is written, Report layout. Stories 12, 25, 43. ADR-0009.

**Blocked by:** 02b.

**Status:** ready-for-agent

- [ ] Releases are fetched before fan-out. A Seed whose fetch raises:
  - gets no branch;
  - shows "Releases could not be fetched (see Failed)." in its section;
  - gets a Failed line in the footer;
  - is left out of coverage, and out of `split_budget` once ticket 06 adds it.
- [ ] A Seed with no Releases in the window gets no branch. Its section says "No Releases this week."
- [ ] Branch failures:
  - a branch fails only when its Researcher's model call fails;
  - it stops, keeps the Claims already supported, and records its error kind (`type(exc).__name__`);
  - the branch wrapper catches anything else, so one branch never erases another's Claims;
  - errors are handled inside nodes, not with `error_handler`.
- [ ] If every Seed failed (and Discovery, once it exists), no Report is written and the exit is non-zero (Interfaces > When no Report is written).
- [ ] Coverage is computed by code: a Release is covered when a supported Claim names it as its Release. The footer lists the uncovered Releases.
- [ ] The README explains that branches queue in the client (the semaphore from ticket 01), and that `OLLAMA_NUM_PARALLEL` defaults to 1 (checked against Ollama's docs on 2026-12-09).
- [ ] Seam 1 tests:
  - one Seed's Releases fetch fails while the others report;
  - one branch's Researcher errors, and its supported Claims survive;
  - a branch node that raises doesn't erase the other branches' Claims;
  - when every Seed fails, there is no Report and the exit is non-zero;
  - coverage and the uncovered list are correct.

## Contract
- Same CLI and `run_watch` as 02a.
- Report:
  - section texts exactly as above;
  - footer `Failed` lines: `<owner/repo>: <error kind>`;
  - footer `Uncovered Releases` lines: `<owner/repo> <tag>`.
- `RunResult` exposes `failures` and `uncovered`.

**From 02b triage:**
- `tests/blackbox/02b` has a strict xfail for the Failed footer (`test_researcher_error_fails_branch_others_report`). This ticket must make it pass, then remove the marker.
- A Seed whose branch failed currently renders an empty `### <tag>` heading with no bullets. Decide its rendering here.

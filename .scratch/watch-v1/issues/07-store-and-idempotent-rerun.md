# 07: Store and idempotent re-run

**What to build:** Every run that writes a Report is stored, so it can be re-read, re-run or backfilled. Re-running the same Watch for the same end date replaces that run without duplicates. A run that writes no Report leaves the old one in place. Spec: Store, CLI; Interfaces > Run entry point, When no Report is written. Stories 5–7. ADR-0006.

**Blocked by:** 03, 05, 06.

**Status:** ready-for-agent

- [ ] SQLite (stdlib) at `db_path`. The CLI uses `RESEARCH_AGENT_DB`, or `data/research_agent.sqlite` by default. Reuse Project 1's `connect()` (`/home/ch40xx/Projects/triage_agent/src/triage_agent/data/store.py`), which creates the folder and the schema.
- [ ] Tables:
  - `runs(watch, topic, end_date, models, usage, cost, coverage, report_md)`, unique on `(watch, end_date)`; `topic` added by ticket 11 (user, 2026-12-10): written from the Watch, NULL on rows stored before it;
  - `claims(run, claim_id, branch, version, text, source_url, evidence, release_tag NULL, status)`, one row per draft;
  - `checks(claim row, by, result, reason)`.
- [ ] `run_watch` gains `db_path` and writes in this order:
  1. render the Report in memory;
  2. write it to a temp file;
  3. in one transaction, delete the old run's rows and insert the new ones;
  4. `os.replace` the temp file into place;
  5. commit.

  Any failure before the commit rolls back, leaving the old file and rows. A `shortcut:` comment notes the crash window between `os.replace` and the commit.
- [ ] The no-Report cases (Interfaces) leave the old Report and rows unchanged and exit non-zero. Every other run exits 0.
- [ ] Seam 1 tests, using `tmp_path` for `db_path` and `reports_dir`:
  - a re-run with the same key leaves one run and no duplicate Claims;
  - when every Seed fails, the old Report file and rows stay unchanged;
  - drafts of every version are stored with their checks.

## Contract
- CLI: `uv run research-agent run <watch.toml> [--end-date YYYY-MM-DD]`.
  - Exit 0 when a Report was written.
  - Non-zero only in the Interfaces no-Report cases.
- Store: `RESEARCH_AGENT_DB`, default `data/research_agent.sqlite`. Tables as above.
- Observable:
  - two runs with the same Watch and end date leave one run in the store;
  - a no-Report run leaves the previous Report file and rows unchanged.

# 02a: Watch file, Releases and ports

**What to build:** The Watcher runs `research-agent run <watch.toml>` and gets a markdown Report that lists, for every Seed, the Releases published in the window. There is no LLM call yet. This ticket lays down the pieces later tickets fill with Claims:
- the Watch model;
- the window rule;
- both ports, with their fakes;
- the Report renderer.

Spec: Watch, Ports, Report; Interfaces > Names and paths, Watch file, Window, Ports, Run entry point, Report layout. Stories 1–5, 7, 8, 31.

**Blocked by:** 01.

**Status:** ready-for-agent

- [ ] The Watch file is loaded into a pydantic model exactly as in Interfaces > Watch file:
  - unknown keys are rejected (`extra="forbid"`);
  - `name` and `seeds` must match their patterns;
  - every `[budget]` key is parsed with its default (ticket 06 enforces the budget);
  - a `discovery_*` value larger than its total is rejected.

  An invalid file exits non-zero with a message naming the bad field.
- [ ] The window follows Interfaces > Window:
  - `end_date` defaults to yesterday in UTC;
  - `--end-date YYYY-MM-DD` overrides it;
  - `in_window(release, start, end)` is a pure function in the core.
- [ ] The ports follow Interfaces > Ports. Build:
  - the `LLM` and `Web` protocols;
  - `ChatResult`, `Release`, `Page`, `WebError`;
  - scripted fakes for tests: an LLM fake that answers by branch, role and turn, and a Web fake with canned Releases, pages and search results.
- [ ] The real Web port's `releases(seed, since)` reuses Project 1's `GitHub` class (`/home/ch40xx/Projects/triage_agent/src/triage_agent/data/github.py`) with two changes:
  1. the token is optional;
  2. the rate-limit wait is capped.

  More rules:
  - Page with `per_page=100` until you reach a Release older than `since`.
  - Check in GitHub's docs that Releases are listed newest first, and note the answer in a code comment.
  - `GITHUB_TOKEN` is sent only to the GitHub API.
  - `fetch` and `search` raise `NotImplementedError` until ticket 04.
- [ ] `run_watch(watch, *, llm, web, reports_dir, end_date=None) -> RunResult` (Interfaces > Run entry point). It writes `reports/<name>/<end date>.md`.
- [ ] The Report follows Interfaces > Report layout. With no Claims yet:
  - each Seed section shows its Release tags as headings with nothing under them;
  - a Seed with no Releases says "No Releases this week.";
  - every Release is listed under "Uncovered Releases";
  - Cost shows "- no model calls".

  Ticket 02b fills in the same layout. A Releases fetch error may end the run here; ticket 05 isolates it.
- [ ] Direct tests:
  - Watch validation: unknown key, bad name, bad seed, `discovery_*` larger than its total;
  - `in_window`: both boundaries, drafts, pre-releases;
  - the GitHub adapter's paging and token handling, with `httpx.MockTransport`.
- [ ] Seam 1 test: a two-Seed Watch with the fake Web renders both sections, their tag headings and the Uncovered list. A Seed with no Releases says so.
- [ ] The README shows how to run it.

## Contract
- CLI: `uv run research-agent run <watch.toml> [--end-date YYYY-MM-DD]`.
  - It exits 0 and writes `reports/<name>/<end date>.md`.
  - An invalid Watch file exits non-zero with a message naming the field.
- Interfaces: Names and paths, Watch file, Window, Ports, Run entry point, Report layout (in the zero-Claim form above).
- Pure function: `in_window`.
- Module paths (pinned after the 02a black-box tests):
  - `research_agent.watch`: `Watch`, `load_watch`, `window(end_date, window_days)`, `in_window`, `default_end_date`;
  - `research_agent.run`: `run_watch(watch, *, llm, web, reports_dir, end_date=None)`;
  - `research_agent.ports`: the port types;
  - `research_agent.web`: `GitHubWeb(token=None, *, transport=None, sleep=time.sleep)`.

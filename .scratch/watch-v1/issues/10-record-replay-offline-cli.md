# 10: Record/replay and offline CLI tests (Seam 2)

**What to build:** A developer can record a real run's LLM and web responses and replay them offline, so the CLI can be tested end to end with no network. Recordings never hold credentials. After a prompt edit, replay still serves the old output, so replay tests plumbing and parsing, not prompt quality. Spec: Record/replay, Testing Decisions > Seam 2; Interfaces > Record/replay files. Story 47. ADR-0014.

**Blocked by:** 04, 06, 07, 08, 09.

**Status:** ready-for-agent

- [ ] A recorder and a replayer wrap both ports. Files and keys are exactly as in Interfaces > Record/replay files.
  - The recorder saves responses only, never requests or credentials.
  - Failures are recorded as `{"error": {kind, message}}` and replayed as the same `WebError`.
- [ ] The LLM turn counts from 1 for each (branch, role).
- [ ] A missing key raises `ReplayMiss(key)`, which aborts the run: no Report, non-zero exit, and a message naming the key. It bypasses branch isolation.
- [ ] CLI: `run <watch.toml> [--end-date YYYY-MM-DD] [--record DIR | --replay DIR]`.
- [ ] Fixture setup:
  - `tests/fixtures/watch.toml` has one Seed and a budget of 2 searches and 4 fetches;
  - `make record-fixture` runs `run tests/fixtures/watch.toml --end-date <fixed date> --record tests/fixtures/replay/thin`.
- [ ] Seam 2 test:
  - runs the CLI with `--replay tests/fixtures/replay/thin --end-date <same date>`, with network calls blocked (for example, by patching `socket.socket.connect` to raise);
  - checks the Report file and the stored run;
  - skips with a reason when the fixture folder is missing.
- [ ] Unit tests for the recorder and replayer, using the fake ports:
  - a round trip;
  - an error recorded and replayed;
  - a `ReplayMiss`;
  - no credentials in the files.
- [ ] Use no record/replay library unless the dispatch brief says otherwise.

**Watcher step (outside the checklist):** after the merge, run `make record-fixture` (it needs Ollama and `TAVILY_API_KEY`). Then commit the fixture and re-run the Seam 2 test.

- Deferred from 07 (needs replay): black-box drive `run --replay` to check exit 0 + Report written, all-Seeds-fail exits non-zero with old Report/rows unchanged, `RESEARCH_AGENT_DB` override and default `data/research_agent.sqlite`.
- Deferred from 09 (needs replay): CLI end-to-end with Discovery ("Found this week" in the written Report); first live smoke of the Discovery prompt against Ollama/Tavily.

## Contract
- CLI: `uv run research-agent run <watch.toml> [--end-date YYYY-MM-DD] [--record DIR | --replay DIR]`.
- With `--replay`, the run makes no network calls.
- A key with no recording makes the run exit non-zero, with a message naming the key.
- `DIR/llm.json` and `DIR/web.json` hold responses only, with no credentials.

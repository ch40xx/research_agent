# 13: Critic eval and recall eval

**What to build:**
- One command measures how often the Critic lets a false Claim through, for each of three models.
- Another command collects release coverage from stored runs.
- Every run writes a results file, so any number in the README can be traced to a run.

Spec: Evals; Interfaces > Evals, Record/replay files. Stories 41–44. ADR-0004, ADR-0005, ADR-0011.

**Blocked by:** 10, 12.

**Status:** ready-for-agent

- [ ] `eval critic` works as in Interfaces > Evals.
  - Models are built through `client_for_model`.
  - Default models: `qwen3.5:9b`, `gemma4:12b`, and `openrouter:meta/muse-ember-1.1:free` (D10; `EVAL_MODELS` in the Makefile).
- [ ] False-accept rate first, false-reject rate second, each as `{k, n, rate}`.
  - A Critic parse failure counts as wrong in both: a false accept on a not-supported row, a false reject on a supported row.
  - Parse failures are also reported as `parse_failures`.
  - Run-time behaviour is unchanged.
- [ ] The eval reads `audit_result.json`. If it's missing or didn't pass:
  - the results file is still written, with `headline: null` and the reason;
  - the exit is 0.
- [ ] `claude_critic: true` when a Critic model is a Claude model (ADR-0005).
- [ ] The results file follows Interfaces > Evals, including the git state and the prompt hash. Reuse from Project 1 (`/home/ch40xx/Projects/triage_agent/src/triage_agent/evals/`):
  - `run_rows` in `run_eval.py`, so a stopped run can resume;
  - the `holdout_blockers` pattern;
  - `meta.py`.

  Results record the seed: temperature 0 isn't repeatable across Ollama sessions (Project 1 ADR 0013).
- [ ] `eval recall --watch NAME` collects coverage from every stored run of that Watch.
- [ ] `make eval` runs `eval critic --set evals/labelled.jsonl --split holdout --models $(EVAL_MODELS)`.
- [ ] Replay:
  - `eval critic` takes `--record DIR` or `--replay DIR`, with keys `eval|<model>|<row id>`;
  - fixtures are `tests/fixtures/labelled.jsonl` (a handful of rows) and `make record-eval-fixture`;
  - the Seam 2 test skips without the fixture, and checks that each model's results come from its own recordings.
- [ ] Direct tests for the metric maths, including parse failures.
- [ ] README numbers come only from these results files.

**Watcher step (outside the checklist):** set `OPENROUTER_BASE_URL` and `OPENROUTER_API_KEY` in `.env`. Free model: expect per-minute and per-day caps, so resume with `run_rows`. Then run `make record-eval-fixture` and commit the fixture.

## Contract
- CLI:
  - `uv run research-agent eval critic --set <file> --split dev|holdout --models <m1,m2,m3> [--record DIR | --replay DIR]`;
  - `uv run research-agent eval recall --watch <name>`.
- Results files, the headline rule and the model spec format: Interfaces > Evals.
- `make eval` as above.

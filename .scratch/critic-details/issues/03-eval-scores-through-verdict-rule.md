# 03: The eval scores through the Verdict rule

**What to build:** `research-agent eval critic` measures the Critic that actually runs. It sends the same prompt, message builder and schema as the run, and scores each row through the Verdict rule. Its checkpoint hash changes whenever the prompt, the schema or the Verdict rule changes, so an older checkpoint is never reused.

Spec: Interfaces > Contracts (Eval); Implementation Decisions > Eval; Testing Decisions > Eval seam, Migrated tests; Ship gate step 1.

**Blocked by:** 02.

**Status:** ready-for-agent

- [ ] `evals.judge_row` uses `CRITIC_SYSTEM`, `agents.critic_messages` and `CriticReply`. A row's outcome is `verdict_from(...).verdict`, or `PARSE_FAILURE` when the reply doesn't validate. `PARSE_FAILURE` still counts as wrong in both rates.
- [ ] `evals.prompt_sha256()` hashes `CRITIC_SYSTEM`, the `CriticReply` schema, and the source of the `research_agent.claims` and `research_agent.guard` modules (`inspect.getsource`).
- [ ] The rate maths, the results-file shape, the seed and the checkpoint resume rules don't change.
- [ ] Eval-seam tests (no network):
  - the test records its own marked-Detail replies in a temp dir and replays them, and they are scored through the Verdict rule;
  - the results file's `prompt_sha256` differs from the hash in `evals/results/critic-holdout-20261210T143358Z.json`;
  - a change to the `claims` module source alone changes the hash, so a resumed run re-scores.
- [ ] Migrate bb `13` and `test_evals.py` to marked-Detail replies that give the same outcomes. Delete the local `ruling` shim slice 02 added there.
- [ ] Mark the `test_evals.py` test that replays the committed `tests/fixtures/replay/eval` fixture expected-fail, with the reason "eval fixture predates CriticReply". Do not re-record any fixture.

**Watcher step (outside the checklist):** the Ship gate (dev runs, holdout, pass or miss) starts after this ticket is green.

## Contract
- `research_agent.evals.judge_row(...)` and `research_agent.evals.prompt_sha256() -> str`; signatures unchanged.
- Uses `research_agent.claims.CriticReply` and `verdict_from` (ticket 01), and `research_agent.agents.CRITIC_SYSTEM` and `critic_messages` (ticket 02).

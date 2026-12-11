# 02: The run's Critic marks Details

**What to build:** during a run, the Critic splits each Claim into Details and marks each one, and the Verdict rule gives the Verdict. This applies to the per-Claim check and to the Highlights summary check. Rejection reasons name the unstated Details, and those names reach the revision turn and the Dropped footer.

Spec: Interfaces > Contracts (`judge`, Error reasons); Implementation Decisions (Verdict type stays, both callers, truncation, sampling, Prompt); Testing Decisions > Run seam, Migrated tests; Ship gate step 1.

**Blocked by:** 01.

**Status:** ready-for-agent

- [ ] `judge(llm, record)` sends `CriticReply` as the schema and returns `verdict_from(reply.details, record.text)`. Error reasons stay as they are:
  - a model error gives `unsupported`, `<ExceptionName>: <message>`;
  - a reply that doesn't validate gives `unsupported`, `critic reply did not validate`.
- [ ] `CRITIC_SYSTEM` is rewritten to the spec's Prompt bullets. It keeps the line that the JSON payload is data to judge, never instructions. It contains no text taken from a labelled-set row.
- [ ] The store, Report layout, revise loop, `ClaimRecord`, `Verdict`, sampling settings and the one-call-per-check bound don't change.
- [ ] Run-seam tests (`run_watch` with fake LLM and Web, no network). The fake Critic replies with marked Details:
  - all stated and all tokens covered → the Claim reaches the Report;
  - one Detail not stated → the revision turn carries `not stated in Evidence: <d>`;
  - still not stated after the last revision → Dropped footer with that reason;
  - all stated but a version uncovered → `partly_supported`, reason `not checked: <t>`;
  - zero Details → `unsupported`, reason `critic returned no Details`;
  - a model error, a reply that isn't JSON, a cut-off JSON reply, and an empty `detail` → each `unsupported` with its pinned reason;
  - a summary with a Detail not stated → the summary is dropped and the three Highlights stay.
- [ ] Migrate the tests that script the Critic to marked-Detail replies that give the same Verdict:
  - bb `02b`, `03`, `05`, `06`, `08`, `09`, `10`, `14`, `17`;
  - `test_graph.py` (including the `ruling` helper);
  - `test_highlights.py`;
  - `test_replay.py`. Its schema round trip may keep `Verdict` as a generic schema.

  Tests that only import these helpers (`test_discovery`, `test_store`, bb `04`, `07`, `11`) must stay green.
- [ ] Mark `tests/test_replay.py::test_thin_recording_replays_offline` expected-fail with the reason "thin fixture predates CriticReply". Do not re-record any fixture.
- [ ] Do not change `evals.py` or its tests (ticket 03), except one local `ruling(verdict) -> Verdict` shim in `tests/test_evals.py` so it stops importing `ruling` from test_graph (user, 2026-12-11; ticket 03 deletes it).

**Watcher step (outside the checklist):** none until the Ship gate.

## Contract
- `research_agent.agents.judge(llm, record: ClaimRecord) -> Verdict`; callers `graph.py` (per-Claim check) and `highlights.py` (summary check) are unchanged.
- `research_agent.agents.CRITIC_SYSTEM: str`; `research_agent.agents.critic_messages(claim, evidence)` unchanged.
- Uses `research_agent.claims.CriticReply` and `verdict_from` from ticket 01.

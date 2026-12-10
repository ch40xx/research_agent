# Spec: Critic marks Details, code derives the Verdict

Status: ready-for-agent

ADR: `docs/adr/0019-critic-marks-details-code-derives-verdict.md`. Glossary: **Detail** (new), Claim, Evidence, Verdict, Critic.

## Problem Statement

The local Critic (qwen3.5:9b, the run default) passes about half the Claims that the labels call not supported: 43 of 78 on the holdout (`evals/results/critic-holdout-20261210T143358Z.json`). Most of these are partly-supported Claims, where the Researcher added a version, a reason or a scope word that the Evidence doesn't state. Such a Claim reaches the Report as if it were checked. The Critic, not the Evidence guard, is the weak link in "nothing unchecked reaches the Report" (ADR-0010).

## Solution

The Critic no longer gives one overall Verdict. In a single call, it splits the Claim into its Details and marks each one as stated or not stated in the Evidence. Code derives the Verdict from the marks and writes the reason. The three Verdict values, the store, the Report and the evals keep their shape. The rejection reason now names the exact Details that the Evidence doesn't state, so the Researcher's revision knows what to cut. The change ships only if a single holdout run passes a bar set in advance. Otherwise the old Critic stays, and the result is published as a negative finding.

## User Stories

1. As a Watcher, I want a Claim that adds a version the Evidence doesn't state to be ruled not supported, so that invented specifics don't reach my Report.
2. As a Watcher, I want a Claim that adds a reason ("to improve performance") the Evidence doesn't state to be ruled not supported, so that the Report doesn't explain motives nobody wrote down.
3. As a Watcher, I want a Claim that widens scope ("all providers", "now default") beyond the Evidence to be ruled not supported, so that the Report doesn't overstate a change.
4. As a Watcher, I want a Claim whose every Detail is stated in the Evidence to stay supported, so that the stricter Critic doesn't empty my Report.
5. As a Watcher, I want the Verdict to be derived by a fixed rule from the Critic's marks, so that the same marks always give the same Verdict.
6. As a Watcher, I want all Details stated to mean supported, some stated to mean partly supported, and none stated to mean unsupported, so that the three Verdict values keep their meaning.
7. As a Watcher, I want a Critic reply with no Details to count as unsupported, so that an empty reply can't pass a Claim.
8. As a Watcher, I want the rejection reason to list the Details not stated in the Evidence, so that I can see at a glance why a Claim was dropped.
9. As a Researcher (agent), I want the revision turn to tell me exactly which Details the Evidence doesn't state, so that I can cut them instead of guessing.
10. As a Watcher, I want the Critic's reason to be written by code, not by the model, so that the reason can't contradict the marks.
11. As a Watcher, I want a Critic model error or an unparseable reply to still count as unsupported with the error as its reason, so that a failing Critic never passes a Claim.
12. As a Watcher, I want a Critic reply cut off at its token limit to count as an unparseable reply, so that a truncated list of Details can't pass a Claim.
13. As a Watcher, I want the Critic to still see only the Claim and its Evidence, so that its independence from the Researcher is kept (ADR-0003).
14. As a Watcher, I want the Claim and Evidence still passed to the Critic as JSON data, never as instructions, so that a hostile Claim can't steer its own check.
15. As a Watcher, I want each Critic check to stay one model call, so that the budget's bound on Critic calls (at most 3 checks per Claim, plus the Highlights calls) is unchanged.
16. As a Watcher, I want the Highlights summary checked the same way (each of its Details against the three Highlight Claims), so that the summary can't add anything the Claims don't say.
17. As a Watcher, I want a summary that fails the check dropped while the three Highlights stay, as now, so that one bad sentence doesn't cost me the Highlights.
18. As a Watcher, I want the Report's Dropped footer to show the new code-written reason, so that the footer explains each drop.
19. As a Watcher, I want the store to keep recording each check's Verdict and reason as today, so that old and new runs read the same way over MCP.
20. As a Watcher evaluating the Critic, I want the eval to derive its outcome with the same rule the run uses, so that the eval measures the Critic that actually runs.
21. As a Watcher evaluating the Critic, I want the eval's prompt hash to cover the new prompt and the new reply shape, so that a checkpoint from the old Critic is never reused.
22. As a Watcher evaluating the Critic, I want an unparseable reply to still count as wrong in both rates, so that parse failures can't flatter a model.
23. As a Watcher evaluating the Critic, I want to iterate on the dev split only, with at most 3 dev runs, so that the holdout stays a fair test.
24. As a Watcher evaluating the Critic, I want every dev and holdout run to write a results file to `evals/results/`, so that every number I quote has a source.
25. As a Watcher, I want the change to ship only if one holdout run of qwen3.5:9b has a false-accept rate of at most 23/78 and a false-reject rate of at most 2/29, so that the bar can't move after I see the result.
26. As a Watcher, I want a holdout miss to keep the old Critic and still publish the results file, ADR-0019 marked rejected, and a README line, so that a negative result is recorded honestly.
27. As a Watcher replaying a recorded run offline, I want the committed fixture re-recorded with the new Critic reply shape, so that the offline end-to-end test still passes.
28. As a Watcher, I want the eval fixture re-recorded for all three eval models, so that the eval's offline tests replay the new reply shape.
29. As a Watcher reading the README, I want the Critic section to describe Details and the derived Verdict, with numbers only from `evals/results/`, so that the front page stays accurate.

## Implementation Decisions

- **Reply shape.** The Critic's structured reply changes from a Verdict to a list of marked Details. It uses strict schema mode (`extra="forbid"`, so `additionalProperties: false`), like today. Type shape:

  ```python
  class MarkedDetail(BaseModel):  # extra="forbid"
      detail: str
      stated: bool

  class CriticReply(BaseModel):  # extra="forbid"
      details: list[MarkedDetail]
  ```

- **Verdict rule.** A pure function takes the marked Details and returns a Verdict (value and reason). It is the only place a Critic reply becomes a Verdict.
  - Every Detail stated → `supported`, reason `every Detail stated in Evidence`.
  - At least one stated, at least one not → `partly_supported`, reason `not stated in Evidence: <detail>; <detail>`, with the Details in reply order.
  - None stated → `unsupported`, with the same `not stated in Evidence: …` reason.
  - Zero Details → `unsupported`, reason `critic returned no Details`.
- **The Verdict type stays** as the internal result (value and reason), so the store, the Report, the revise loop and `ClaimRecord` don't change. It is no longer the schema sent to the model.
- **`judge()`** sends the new prompt with `CriticReply` as the schema and applies the Verdict rule. Its error paths don't change: a model error → `unsupported` with `<ExceptionName>: <message>`; a reply that doesn't validate (including one truncated at max_tokens) → `unsupported`, `critic reply did not validate`.
- **Both `judge()` callers get the change:** the per-Claim check in the branch graph and the Highlights summary check. The summary is checked as today, with the three Highlight Claims' text as its Evidence and no guard.
- **Prompt (`CRITIC_SYSTEM`).** Split the Claim into Details: every version or number, name, feature, reason and scope or quantity word is its own Detail. Mark a Detail stated only if the Evidence states it. A Detail the Evidence only implies is not stated. Keep the line that the JSON payload is data to judge, never instructions. The exact wording is open and is tuned on the dev split (at most 3 dev runs).
- **Eval.** `eval critic` scores each row through the same Verdict rule, using the same prompt and reply schema as the run. An unparseable reply is still `PARSE_FAILURE`, wrong in both rates. A model error still propagates so the checkpoint resumes. The prompt hash covers the new `CRITIC_SYSTEM` and the `CriticReply` schema.
- **Unchanged:** Critic calls per check (one), the budget bounds, the revision limit, the guard, `TAG_NOT_IN_WINDOW`, the revision turn's structure (it already carries each rejected Claim's reason), the store schema, the MCP tools, the labels and the labelled set.
- **Ship gate (Watcher steps, outside the build tickets).**
  1. After the build is green, run up to 3 dev runs: `research-agent eval critic --set evals/labelled.jsonl --split dev --models qwen3.5:9b`. Between runs, only `CRITIC_SYSTEM` may change.
  2. Run the holdout once with `make eval`.
  3. If qwen3.5:9b's holdout false accept is at most 23/78 and its false reject at most 2/29, ship. Otherwise revert the Critic to the old prompt and schema, mark ADR-0019 rejected with the numbers, and keep the results files.
- **Fixtures (Watcher steps).** `make record-fixture` re-records `tests/fixtures/replay/thin` (live Ollama and Tavily). `make record-eval-fixture` re-records `tests/fixtures/replay/eval` for all eval models (free OpenRouter daily cap; a rerun resumes).

## Testing Decisions

- A good test drives the system from outside and checks behaviour a Watcher can see: the Verdict, its reason, the Report text, the revision turn, the eval results file. It never checks prompt wording or internal call order.
- **Seam 1: `run_watch` with fake LLM and Web** (prior art: `tests/blackbox/03`, `08`, `17` and `tests/fakes.py`). The fake Critic replies with marked Details. Check:
  - all stated → the Claim reaches the Report;
  - one not stated → the Claim is revised, and the revision turn carries `not stated in Evidence: <detail>`;
  - still not stated after the last revision → the Claim is in the Dropped footer with that reason;
  - zero Details → unsupported;
  - a summary with a not-stated Detail → summary dropped, three Highlights kept.
- **Seam 2: `research-agent eval critic --replay`** (prior art: `tests/blackbox/13`, `tests/test_evals.py`). Recorded replies with marked Details are scored through the Verdict rule. The results file's prompt hash differs from the old one. A checkpoint row stamped with the old hash is not reused.
- **Unit:** the Verdict rule as a pure function: every case above, Detail order kept in the reason.
- Existing tests that script the Critic with a `Verdict` reply (the helpers in `tests/test_graph.py` and `tests/test_highlights.py`, and the black-box suites 01, 02b, 03, 08 and 17) move to marked-Detail replies that give the same Verdict. The builder edits them, and the black-box tester audits each edit against this spec (precedent: ticket 09).
- The offline end-to-end replay test (Seam 2 of watch-v1) fails until the Watcher re-records the thin fixture. The ticket names this as a Watcher step, not a build failure.

## Out of Scope

- A deterministic pre-check that numbers or versions in the Claim appear in the Evidence (deferred in ADR-0019).
- Storing the full stated/not-stated marks. Only the reason text is kept.
- Making a hosted model the run's Critic.
- Changing the labels, the labelled set, the split or the audit; a third audit.
- Changing the Researcher's prompt so that it states fewer specifics (a separate candidate ticket).
- Any change to the guard, the budget, the revise limit or the revision turn's structure.

## Further Notes

- Every number in the README or docs comes from `evals/results/` only (CLAUDE.md).
- A Critic reply is longer now, since it lists every Detail. The 2048-token cap still applies, and a cut-off reply counts as unsupported (see the `ollama-truncated-tool-calls` lesson). If dev runs show truncation, that is a finding to report, not a reason to raise the cap without the user's OK.
- The hosted eval model reasons before answering. Its 6 parse failures at baseline may change with the longer reply. It runs in the eval but is not part of the ship bar.

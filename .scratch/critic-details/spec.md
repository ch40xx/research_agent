# Spec: Critic marks Details, code derives the Verdict

Status: ready-for-agent

Decision: [ADR-0019](../../docs/adr/0019-critic-marks-details-code-derives-verdict.md). Terms (Claim, Evidence, Verdict, Critic, Researcher, Watcher, Report, Highlights, guard, budget, labelled set, dev/holdout): [GLOSSARY.md](../../GLOSSARY.md) and the [watch-v1 spec](../watch-v1/spec.md). Eval and labelling protocol: [evals/README.md](../../evals/README.md). **Detail** is new: one thing a Claim says that the Critic checks separately against the Evidence.

## Problem Statement

Only a `supported` Claim reaches the Report. "Not supported" means partly supported or unsupported, everywhere (watch-v1). The local Critic (qwen3.5:9b, the run default) rules more than half of the not-supported holdout Claims supported: 43 of 78. It rules 0 of the 29 supported ones otherwise (`evals/results/critic-holdout-20261210T143358Z.json`). Such a Claim reaches the Report as supported. The Evidence guard (ADR-0012) checks that the Evidence is real. Whether the Claim says more than the Evidence is the Critic's job, and its false-accept rate is the problem (ADR-0003, ADR-0004).

Of the 78 not-supported holdout rows, 62 are partly supported (46 real Researcher drafts, 16 perturbed copies) and 16 are perturbed unsupported copies. Per the labelling protocol, a partly-supported Claim adds a version, a reason or a scope word that the Evidence doesn't state, and the perturbations are wrong version, swapped feature and overstated scope. The kinds of Detail the prompt names (see Prompt) come from that protocol, not from holdout outcomes: the baseline run kept no per-row replies. The 43 false accepts therefore can't be split into real and perturbed rows.

These labels are the blind model's. Two human audits each scored 22/30 against a 27/30 bar, so every results file has `headline: null`. The ship bar below compares two Critics on the same labels. It reads the per-model counts, not the headline (see Risks for label noise).

## Solution

In a single call, the Critic splits the Claim into Details and marks each one as stated or not stated in the Evidence. A pure function in code, **the Verdict rule**, derives the Verdict from the marks and writes the reason. Its **coverage check** also requires every version or number in the Claim to appear in some Detail. The three Verdict values, the store schema, the Report layout and the eval's rates keep their formats. A rejection reason names the Details the Evidence doesn't state, so the revision turn tells the Researcher what to cut. The change ships only if one holdout run passes a bar set in advance (see [Ship gate](#ship-gate)). Otherwise the code is not merged, and the result is committed as a negative finding.

## User Stories

1. As a Watcher, I want a Claim that adds a version the Evidence doesn't state to be ruled not supported, so that invented specifics don't reach my Report.
2. As a Watcher, I want a Claim that adds a reason ("to improve performance") the Evidence doesn't state to be ruled not supported, so that the Report doesn't explain motives nobody wrote down.
3. As a Watcher, I want a Claim that widens scope ("all providers", "now default") beyond the Evidence to be ruled not supported, so that the Report doesn't overstate a change.
4. As a Watcher, I want a Claim whose text attaches a feature to the wrong project, or names the wrong version, to be ruled not supported, so that swapped facts don't pass just because each word appears somewhere in the Evidence.
5. As a Watcher, I want a Claim whose every Detail is stated in the Evidence to stay supported, so that the stricter Critic doesn't empty my Report.
6. As a Watcher, I want the Verdict derived by the Verdict rule from the Critic's marks, so that the same marks always give the same Verdict.
7. As a Watcher, I want all Details stated to mean supported, some to mean partly supported, and none to mean unsupported, so that the three Verdict values keep their meaning.
8. As a Watcher, I want a Critic reply with no Details to count as unsupported, so that an empty reply can't pass a Claim.
9. As a Watcher, I want a version or number in the Claim that no Detail covers to stop the Claim being supported, so that the Critic can't pass a Claim by leaving a version or number out of its split.
10. As a Watcher, I want the reason for a supported Claim to list the Details it was checked on, so that I can see afterwards whether a passed Claim was split too coarsely.
11. As a Watcher, I want the rejection reason to list the Details not stated in the Evidence, so that I can see why a Claim was dropped.
12. As a Researcher (agent), I want the revision turn to name the Details the Evidence doesn't state, so that I can cut them instead of guessing.
13. As a Watcher, I want the reason assembled by code from the marks (it quotes the Critic's Detail text, never a free-text explanation), so that the reason can't contradict the marks.
14. As a Watcher, I want a Critic model error, or a reply that doesn't validate, to count as unsupported with a pinned reason, so that a failing Critic never passes a Claim.
15. As a Watcher, I want a reply cut off at its token limit to count as a reply that doesn't validate, so that a truncated list of Details can't pass a Claim.
16. As a Watcher, I want the Critic to still see only the Claim and its Evidence, so that its independence from the Researcher is kept (ADR-0003).
17. As a Watcher, I want the Claim and Evidence still passed to the Critic as a JSON payload, so that text inside them is judged, not followed as instructions.
18. As a Watcher, I want each Critic check to stay one model call, so that the budget's bound is unchanged: at most 3 checks per Claim (a first check plus one after each of 2 revisions), and 3 calls after the merge for Highlights and summary.
19. As a Watcher, I want the Highlights summary checked the same way (each of its Details against the three Highlighted Claims), so that a summary Detail the Claims don't state fails the check.
20. As a Watcher, I want a failed summary dropped while the three Highlights stay, as now, so that a failed summary doesn't cost me the Highlights.
21. As a Watcher, I want the Report's Dropped footer to show the new reason, so that the footer explains each drop.
22. As a Watcher, I want the store to keep recording each check's Verdict value and reason in the same fields, so that old and new runs have the same shape over MCP.
23. As an evaluator, I want the eval to derive its outcome with the Verdict rule, so that the eval measures the Critic that actually runs.
24. As an evaluator, I want the eval's prompt hash to cover the new prompt and the new reply schema, so that a checkpoint from the old Critic is never reused.
25. As an evaluator, I want a reply that doesn't validate to still count as wrong in both rates, so that parse failures can't lower a model's error rates.
26. As an evaluator, I want to tune on the dev split only, with at most 3 dev runs, so that the holdout stays unseen during tuning.
27. As an evaluator, I want every dev and holdout run to write a results file to `evals/results/`, so that every number I quote has a source.
28. As a Watcher, I want the change to ship only if one holdout run of qwen3.5:9b has false accept ≤ 23/78 and false reject ≤ 2/29, so that the bar can't move after I see the result.
29. As a Watcher, I want a holdout miss handled exactly as the Ship gate's miss step says, so that a negative result is committed with its numbers.
30. As a Watcher replaying a recorded run offline, I want the committed fixtures re-recorded only after the gate passes, so that a miss costs no re-recording.
31. As a Watcher reading the README, I want the Critic section to describe Details and the Verdict rule, with numbers only from `evals/results/`, so that the README stays accurate.

## Interfaces

Amends [watch-v1](../watch-v1/spec.md) Interfaces > Model replies > Critic (`{verdict, reason}` becomes `CriticReply`) and Graph > Critic ("returns a Verdict" becomes "marks Details; the Verdict rule gives the Verdict"). It amends [GLOSSARY.md](../../GLOSSARY.md) as follows:
- **Critic:** "The agent that marks each Detail of a Claim as stated or not stated in its Evidence."
- **Verdict:** "The ruling on one Claim: supported, partly supported or unsupported. The Verdict rule gives it from the Critic's marks; a failed Critic call gives unsupported."
- **Verdict rule** (new): "The fixed rule in code that turns the Critic's marks on one Claim into a Verdict."
- **Label:** "The ground-truth value (supported, partly supported or unsupported) for one Claim in the eval set, given by the blind labeller or by the Watcher."

These amendments are made on a gate pass only. On a miss, watch-v1 and these four entries stay as they are.

- **Critic reply** (strict schema mode, `additionalProperties: false`). Type shape:

  ```python
  class MarkedDetail(BaseModel):
      model_config = ConfigDict(extra="forbid")
      detail: str
      stated: bool

  class CriticReply(BaseModel):
      model_config = ConfigDict(extra="forbid")
      details: list[MarkedDetail]
  ```

- **The Verdict rule:** `research_agent.claims.verdict_from(details: list[MarkedDetail], claim: str) -> Verdict`. It is pure, and it is the only place a validated Critic reply becomes a Verdict.
  - Each Detail's text is whitespace-collapsed (runs of spaces and newlines become one space) before it is written into a reason.
  - **Coverage check.** A token is a whitespace-separated piece of `normalise(text)` (the guard's normaliser, `research_agent.guard.normalise`) that contains a digit, after this clean-up:
    - strip the surrounding characters `` .,;:()[]"'`!? ``;
    - remove a trailing `'s` and a leading `v`;
    - drop a `,` between digits (`1,000` → `1000`).
    A Claim token is **uncovered** if it doesn't equal any token of any Detail (whole-token match, not substring). Uncovered tokens are listed in Claim order, without repeats, as they appear in the Claim after the clean-up.
  - The cases below apply in order; the first match wins.
    1. Zero Details → `unsupported`, reason `critic returned no Details`.
    2. Every Detail stated and no uncovered token → `supported`, reason `every Detail stated in Evidence: <d>; <d>`.
    3. No Detail stated → `unsupported`.
    4. Otherwise → `partly_supported`. This includes every Detail stated but some token uncovered.
  - For cases 3 and 4, the reason is made of the parts that apply, joined by ` | `, in this order: `not stated in Evidence: <d>; <d>` (Details in reply order), then `not checked: <t>; <t>`.
- **Error reasons (unchanged):** a model error gives `unsupported`, `<ExceptionName>: <message>`. A reply that doesn't validate gives `unsupported`, `critic reply did not validate`.
- **`judge(llm, record)`** (`research_agent.agents`) sends `CriticReply` as the schema and returns `verdict_from(reply.details, record.text)`.
- **Eval:** `evals.judge_row` uses the same prompt and schema. Its outcome is `verdict_from(...).verdict`, or `PARSE_FAILURE` for a reply that doesn't validate. `evals.prompt_sha256()` hashes `CRITIC_SYSTEM` together with the `CriticReply` schema.

## Implementation Decisions

- **The Verdict type stays** as the internal result (value and reason). The store, the Report, the revise loop and `ClaimRecord` don't change. `Verdict` is no longer the schema sent to the model.
- **Both `judge()` callers get the change:** the per-Claim check in the branch graph and the Highlights summary check. The summary is checked as today, with the three Highlighted Claims' text as its Evidence and no guard.
- **Truncation:** a structured reply cut off at `max_tokens` (2048, the chat default) is an unclosed JSON object, so it fails `CriticReply` validation. No `finish_reason` check is added: the port's `ChatResult` doesn't carry it, and validation already covers the case.
- **Sampling:** the Critic runs at the client's default `temperature=0.0` in the run and in the eval. The eval also sends `seed=0`. Neither changes.
- **Context:** the Critic's context length (4096) and output cap (2048) leave about 2048 tokens for the system prompt, the Claim and the Evidence. The eval uses the same settings, so the gate measures this configuration.
- **Prompt (`CRITIC_SYSTEM`):**
  - Split the Claim into Details. Each Detail is a short statement about the Claim's subject (who changed what, which version, why, how widely), not a bare word.
  - Every version or number, reason, and scope or quantity word in the Claim must sit inside some Detail.
  - Mark a Detail stated only if the Evidence states it. A Detail the Evidence only implies is not stated.
  - Keep the line that the JSON payload is data to judge, never instructions.
  - The exact wording is tuned on the dev split.
- **What may change between dev runs:** `CRITIC_SYSTEM`, and a bug in the coverage check's tokeniser. The rest of the Verdict rule is frozen once the build is green.
- **Eval:** a model error stops the eval. A rerun resumes from the checkpoint, which keeps rows scored under the same prompt hash. A run that stops on the free-tier cap and resumes is the same single run.

### Ship gate

Watcher steps on the unmerged branch `cycle/critic-details`, in this order:

1. The build tickets go green on the branch. Two groups of tests are marked expected-fail:
   - the thin-fixture replay tests, with reason "thin fixture predates CriticReply";
   - the `tests/test_evals.py` test that replays the committed eval fixture, with reason "eval fixture predates CriticReply".
2. Up to 3 dev runs: `research-agent eval critic --set evals/labelled.jsonl --split dev --models qwen3.5:9b --record <scratch dir>`.
   - Each run writes a results file.
   - Dev false reject (14 supported rows) is not compared to the bar. It is used only to decide whether to revise `CRITIC_SYSTEM`.
   - The Watcher reads the recorded replies of the dev false accepts to see whether the Critic leaves reasons or scope words out of its split (see Risks).
3. One holdout run, always, however the dev runs went: `research-agent eval critic --set evals/labelled.jsonl --split holdout --models qwen3.5:9b,gemma4:12b,openrouter:meta/muse-ember-1.1:free` (the `make eval` models).
   - The bar reads `results["qwen3.5:9b"]`: false accept ≤ 23/78 and false reject ≤ 2/29 (baseline 43/78 and 0/29). The Watcher set it before any run.
   - A holdout run that can't finish, because the same row keeps failing with a model error, counts as a miss.
   - A result within one row of the bar is not re-run.
4. **On a pass:**
   - re-record both fixtures (`make record-fixture`, `make record-eval-fixture`) and remove both expected-fails;
   - apply the Interfaces amendments to watch-v1 and the glossary;
   - update the README's Critic section;
   - open the PR.
5. **On a miss:** the code is not merged. The Watcher commits, to a branch off `main`:
   - the dev and holdout results files;
   - this spec;
   - ADR-0019 marked rejected with the numbers;
   - the glossary's **Detail** entry (ADR-0019 uses it);
   - one README line stating the miss.
   watch-v1, the other glossary entries and the fixtures stay as they are.

## Alternatives Considered

The options ADR-0019 records:
- **A hosted model as the run's Critic:** rejected. Its false accept is 6/78, but its false reject is 4/29, it had 6 parse failures, it has a free-tier daily cap, and it breaks the local-first default (ADR-0011).
- **gemma4:12b as the local Critic:** not chosen on its own. Its holdout false accept is 35/78 (bar: 23/78) with false reject 0/29. The Detail prompt can be tried on it later, since the eval already scores it.
- **A code pre-check that every number in the Claim appears in the Evidence:** deferred. It can't catch added reasons or scope words. The coverage check is different: it checks the split, not the Evidence.
- **A stricter prompt only, with one overall Verdict:** rejected. The rule that one unstated Detail sinks the Claim would stay inside the model. The prompt is still tuned in the dev runs, but the rule lives in code.
- **Split and mark in two Critic calls:** rejected. It doubles the Critic calls and changes the budget bound.
- **The Researcher submits the Details:** rejected. The author of a Claim would choose what gets checked.
- **The Critic writes its own reason:** rejected. Free text can drift from the marks.
- **Each Detail must be a verbatim span of the Claim:** rejected. A reason or scope word can sit apart from the subject it qualifies, so a Detail that pairs them is not a span, and false rejects would rise against a 2/29 bar.

## Risks & Mitigations

- **The Critic leaves out a Detail.** The coverage check catches an uncovered version or number. A supported reason lists its Details, so a coarse split is visible afterwards.
  - `shortcut: reasons, scope words and spelled-out numbers ("two", "first") are covered by the prompt only, not by code; add a coverage list for them if the recorded dev replies show the Critic leaving them out of its split.`
- **`not checked:` in the revision turn.** It means the Critic left a number out of its split, not that the Evidence lacks it, so the Researcher may cut a correct number, or the Claim may be dropped. This fails closed (no false accept), but it can raise false rejects in the run in a way the eval doesn't measure, since the eval has no revise loop.
- **Stricter Critic, fewer supported Claims, fewer Highlights.** The false-reject bar limits it. Fewer Highlights in a quiet week is already allowed (watch-v1).
- **Summaries dropped more often.** A summary that ties three Claims together can add a word none of them states. Accepted, and not measured by the gate. Summary survival on the re-recorded thin run is noted in the PR.
- **Label noise.** Each audit scored 22/30, so some labels on both sides may be wrong. A stricter Critic is the one most likely to disagree with a lenient `supported` label, and with a 2/29 tolerance one or two such rows can decide the gate.
  - watch-v1 says to fix the labeller prompt and relabel after a failed audit. This spec departs from that: the Watcher resolved the audit disagreements to the model's labels (commit `cf739cc`).
  - A miss caused by a wrong label is still a miss.
- **The decision rests on a one-row margin.** 2/29 against 3/29 is one row. Sampling is pinned (temperature 0; seed 0 in the eval). A result within one row of the bar is not re-run.
- **Detail text in the reason.** Model text is quoted into the reason, which reaches the revision turn and the Dropped footer. Whitespace collapsing keeps it on one footer line. `;` inside a Detail is not escaped, because the reason is read, not parsed.
- **Longer replies.**
  - In the run, a cut-off reply or a timeout makes the Claim unsupported.
  - In the eval, a cut-off reply is a parse failure, wrong in both rates, so it can cost false accepts as well as false rejects. A timeout stops the eval (see Ship gate step 3).
  - Longer replies also mean more output tokens per check: more cost when a hosted Critic is configured, and more wall-clock time with `LLM_MAX_CONCURRENCY=1`.

## Testing Decisions

- A good test drives the system from outside and checks behaviour a Watcher can see: the Verdict, its reason, the Report text, the revision turn, the eval results file. It never checks prompt wording or internal call order.
- **Run seam: `run_watch` with fake LLM and Web** (prior art: `tests/blackbox/03/`, `tests/blackbox/08/`, `tests/blackbox/17/` and `tests/fakes.py`). The fake Critic replies with marked Details. Check:
  - all stated, all tokens covered → the Claim reaches the Report;
  - one not stated → the Claim is revised, and the revision turn carries `not stated in Evidence: <d>`;
  - still not stated after the last revision → Dropped footer with that reason;
  - all stated but a version in the Claim uncovered → `partly_supported`, reason `not checked: <t>`;
  - zero Details → `unsupported`, reason `critic returned no Details`;
  - a model error, a reply that isn't valid JSON, and a cut-off JSON reply → each `unsupported` with its pinned reason;
  - a summary with a not-stated Detail → summary dropped, three Highlights kept.
- **Eval seam: `research-agent eval critic --replay`** (prior art: `tests/blackbox/13/`, `tests/test_evals.py`). The test records its own marked-Detail replies in a temp dir, as `tests/blackbox/13/` does. They are scored through the Verdict rule. The results file's `prompt_sha256` differs from the hash in `evals/results/critic-holdout-20261210T143358Z.json`.
- **Unit:** `verdict_from` as a pure function. Cover each case of the Verdict rule, in order, plus the coverage check's token forms: backticked, `v1.8.2` against `1.8.2`, `1,000` against `1000`, a trailing `'s`, brackets, and `3` not covered by `0.3.1`. Also cover Detail order, ` | ` joining and whitespace collapsing.
- **Migrated tests:** existing tests that script the Critic with a `Verdict` reply move to marked-Detail replies that give the same Verdict:
  - `tests/blackbox/02b/`, `03/`, `05/`, `06/`, `08/`, `09/`, `14/` and `17/`;
  - `tests/test_graph.py`, `tests/test_highlights.py` and `tests/test_evals.py`.
  The builder edits them, and the black-box tester audits each edit against this spec (precedent: watch-v1 ticket 09). `tests/blackbox/01/`, `tests/blackbox/12/`, `tests/test_llm_client.py` and `tests/test_replay.py` use `Verdict` only as a generic schema and don't change.
- **Committed-fixture replay tests:** marked expected-fail until the Ship gate's pass step re-records the fixtures (see Ship gate step 1). Not a build failure.

## Out of Scope

- A deterministic pre-check that numbers or versions in the Claim appear in the Evidence (see Alternatives).
- Catching a Claim filed under the wrong Release when its text is right. The Release is in `release_tag`, which the Critic doesn't see.
- Storing the full stated/not-stated marks. A supported reason lists the Details; a rejection reason lists the ones not stated.
- Making a hosted model, or gemma4:12b, the run's Critic.
- Changing the labels, the labelled set, the split, or running a new audit.
- Changing the Researcher's prompt so that it states fewer specifics (a separate candidate ticket).
- Any change to the guard, the budget, the revision limit, the revision turn's structure, the store schema or the MCP tools.

## Further Notes

- Every number in the README or docs comes from `evals/results/` only (CLAUDE.md).
- The three eval models are `qwen3.5:9b` and `gemma4:12b` (local) and `openrouter:meta/muse-ember-1.1:free` (hosted, run with its provider's default reasoning, ADR-0017).

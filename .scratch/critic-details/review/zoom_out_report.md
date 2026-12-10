# Stage 5: Initial Zoom Out Review

Target: `.scratch/critic-details/spec.md` (full file)
Context: ADR-0019, GLOSSARY.md, ADR-0003, ADR-0010, `.scratch/watch-v1/spec.md`
Reviewers: egm-zoom-out (zoom-out-standard), egm-inventive-catalyst (Mode: REVIEW)

Orchestrator fact check: the eval already sends a fixed `seed=SEED` (`SEED = 0`, `src/research_agent/evals.py:24,45`). Inventive Catalyst finding 3 is therefore partly covered for the eval. The live run does not pin a seed.

---

## Zoom Out (egm-zoom-out)

**Verdict: pass with changes.** The objective is clear (the local Critic passes 43 of 78 not-supported holdout Claims) and so is the motivation (ADR-0010). The design is small and fits the codebase: it keeps the `Verdict` type, so the store, Report, revise loop and MCP are untouched; it reuses `judge()`, `critic_messages()`, the stamp-based checkpoint in `run_rows` and the existing parse-failure scoring; it adds one schema and one pure function, keeps one call per check, and leaves out storing the marks and a numeric pre-check. I found no premature optimisation and no altitude drops. The `CriticReply` code block is the schema the model sees, which is an interface and is the right level of detail.

### 1. Major: the ship bar is measured on labels that failed the audit twice, and the spec doesn't say so
- Where: Problem Statement; Implementation Decisions > Ship gate; story 25.
- Evidence: `evals/results/critic-holdout-20261210T143358Z.json` has `"headline": null` with the reason "label audit failed: 22 of 30 agree, need 27 of 30". `evals/audit_result.json` and `evals/audit-1_result.json` both show 22/30 with `passed: false`.
- The README admits this. The spec quotes 43/78 as settled fact and sets 23/78 and 2/29 as the ship bar without mentioning it. Every gate run will also write `headline: null`.
- ADR-0005 and watch-v1 say no headline number is published below 27/30. The spec has to say how a ship decision can rest on `results[...].false_accept` when the project's own rule refuses to publish that number.
- Ask: one sentence in the Problem Statement and one in the Ship gate. Either say the bar is read from `results`, not `headline`, and accept that limit explicitly, or name what has to happen first.

### 2. Major: the gate runs too late, so a failed gate means undoing a lot of work
- Where: Ship gate and Fixtures (Watcher steps); "revert the Critic to the old prompt and schema".
- As written, the order is: build green → re-record the thin fixture (live Ollama and Tavily) and the eval fixture (free OpenRouter daily cap) → dev and holdout runs.
- If the holdout misses, the revert has to undo the code, the edited black-box tests and both re-recorded fixtures.
- "Revert … to the old prompt and schema" is also unclear. It could mean keeping the Verdict-rule machinery with the old prompt, which would be dead code, or a full revert.
- Simpler: run the gate on the cycle branch before any fixture is re-recorded. The spec already says the thin replay test failing is expected until then. Re-record only if the gate passes. On a miss, merge only the results file, ADR-0019 marked rejected, and the README line. "Revert" then means "don't merge", and there is no fixture churn to undo.

### 3. Major: the list of tests to migrate and audit is wrong
- Where: Testing Decisions, the "Existing tests that script the Critic…" bullet.
- `tests/blackbox/05/test_05.py:84`, `06/test_06.py:104`, `09/test_09.py:34` and `14/test_14.py:63` all script the Critic with `r.parsed = Verdict(...)`. Once `judge()` expects `CriticReply`, they will all fail with "critic reply did not validate". None of them is listed.
- `tests/blackbox/01/test_client.py` is listed, but it defines its own local `Verdict` model to test the client. It needs no change.
- Why it matters: the black-box tester's audit (the ticket 09 precedent) is the safeguard against weakening black-box tests. Four suites would be edited without an audit.
- Fix the list to: 02b, 03, 05, 06, 08, 09, 14, 17, plus `test_graph.py` and `test_highlights.py`. Drop 01.

### 4. Major: the prompt guidance makes Details single words, which can let "swapped feature" Claims through
- Where: Implementation Decisions > Prompt (`CRITIC_SYSTEM`): "every version or number, name, feature, reason and scope or quantity word is its own Detail".
- The glossary defines a Detail as "one thing a Claim says", which is a statement. The prompt guidance lists word categories instead.
- Split into isolated tokens, a Claim like "Project B added feature A", where the Evidence says A was added to C, gives "B" and "feature A". The Evidence may mention both, so both get marked stated. The Claim passes even though the link between them is wrong.
- "Swapped feature" is one of the three perturbation types in the labelled set (README), so this hits the root problem directly.
- Ask: state that each Detail is a short statement about the Claim's subject (who did what, which version, why, how widely), not a bare word. The wording can still be tuned on dev.

### 5. Major: the spec changes a pinned interface without naming the amendments
- Where: the spec as a whole. Watch-v1 Interfaces says "A ticket may add to this section, but must not change it silently."
- This spec changes:
  - watch-v1 Interfaces > Model replies > Critic (`{verdict, reason}` becomes a list of marked Details);
  - watch-v1 Graph > Critic bullet ("It returns a Verdict … with a reason");
  - GLOSSARY "Critic: the agent that gives a Verdict" and "Verdict: the critic's ruling". Code now gives the Verdict; the Critic only marks Details.
- It names none of these edits. The project's habit is dated amendment notes, as tickets 14, 16 and 17 did.
- Ask: one bullet listing the doc amendments, and saying they are undone if ADR-0019 is rejected.

### 6. Nit: the problem statement mixes synthetic and real failures
- Where: Problem Statement, "Most of these are partly-supported Claims, where the Researcher added…".
- 32 of the 107 holdout rows are perturbed copies (count from `evals/labelled.jsonl`). They are probably all among the 78 negatives, and they were written to be exactly version, feature and scope errors.
- The Researcher is also told not to state versions (ADR-0015).
- Without the real-versus-perturbed split of the 43 false accepts, it is unclear how much of the gain would show up in live Reports.
- Ask: add the split as one number, or reword so the errors aren't attributed to "the Researcher".
- If that failure analysis came from reading holdout misses rather than the perturbation design, say so. Otherwise the "holdout stays a fair test" claim (story 23) is weaker than it sounds.

### 7. Nit: the summary's behaviour changes but nothing measures it
- Where: stories 16 and 17.
- The two-sentence summary is a synthesis over three Claims. Wording that ties them together ("three releases focus on…") will often be marked not stated, so summaries may be dropped much more often.
- The gate measures only per-Claim checks. One line under Further Notes noting this as an accepted, unmeasured effect would be enough. Nothing needs building.

### 8. Nit: Seam 2 retests an existing mechanism
- Where: Testing Decisions > Seam 2, "A checkpoint row stamped with the old hash is not reused."
- `tests/test_evals.py:160` already tests that stale stamps are skipped. What's new is only that the hash changes, which the "prompt hash differs" check already covers. Drop the duplicate test.

**Codebase reuse:** no new utilities are needed beyond `CriticReply`/`MarkedDetail` and the pure Verdict-rule function. The rule belongs next to `Verdict` in `src/research_agent/claims.py`. It should be called from both `agents.judge()` and `evals.judge_row()`, which today make the same chat call with `schema=Verdict`. `evals.prompt_sha256()` (line 50) has to hash `CriticReply` instead of `Verdict`; the spec covers that.

Not checked: whether the `ollama-truncated-tool-calls` lesson or the CLAUDE.md numbers rule exist; holdout row contents beyond the perturbed count. Main risk: finding 1.

---

## Inventive Catalyst (egm-inventive-catalyst, Mode: REVIEW)

Overall, the design is mostly sound. Moving the "one unstated Detail sinks the Claim" rule out of the prompt and into a pure function in code removes a real contradiction: a free-text Verdict and reason that could disagree with each other. Running the eval and the live run through the same rule is also correct. One false compromise matters and two are smaller.

### Finding 1 (Major): the split goes unchecked
- **Affected scope:** Solution / Implementation Decisions, "Reply shape" and "Verdict rule". Also ADR-0019, the rejected option "Split and mark in two Critic calls".
- **False compromise:** The spec treats two things as a forced choice: keeping one Critic call per check, and checking the split into Details separately from the marking. It picks one call, so the same lenient 9B model both decides what the Details are and marks them. Code checks only that there are zero Details or more; nothing checks that the Details cover the Claim. A reply of `[{detail: "LangGraph added streaming", stated: true}]` for a Claim that also says "to improve performance" leaves out the unstated reason, and the rule turns it into `supported`. That is the same leniency the spec exists to fix, now moved into the split step. ADR-0019 rejects "the Researcher submits the Details" because "the author of a Claim would then choose what gets checked". The same reasoning applies here: whoever checks now chooses what gets checked, and nothing verifies that choice. The rule that "every version or number, name, feature, reason and scope or quantity word is its own Detail" exists only in the prompt.
- **Proposed resolution (Extraction / Taking Out):** move the completeness check for the split out of the model and into code, with no second model call.
  - Require each `detail` to be a span of the Claim, checked with the existing guard `normalise()` plus a substring test. A Detail that is not a span of the Claim counts as not stated.
  - Add a cheap coverage check: any version, number or quantity word in the Claim that is not inside some Detail span makes the Verdict at best `partly_supported`, with the reason `not checked: <token>`.
  - This keeps one call per check, so the bound in story 15 holds. The rule lives in code, as ADR-0019 intends. It checks the split rather than the Evidence, so it complements the deferred numbers-in-Evidence pre-check and does not duplicate it.
  - Put it in the same pure Verdict function, so the eval measures it too (story 20).
- **Secondary liabilities:**
  - Verbatim spans make the model's job harder. Reasons and scope words are not always contiguous ("now default for all providers"), so false rejects and validation failures can rise. The 2/29 false-reject bar is already tight.
  - A coverage list (which tokens need a Detail) is new logic that needs unit tests and maintenance.
  - It adds a third cause of `unsupported` that the dev-run budget (at most 3 runs) has to cover.
  - If adopted, it changes the meaning of what ships, so it belongs in this spec's dev iterations or ADR, not a later ticket.

### Finding 2 (Nit): supported Claims leave no record of their Details
- **Affected scope:** Out of Scope, "Storing the full stated/not-stated marks"; the Verdict rule's supported reason.
- **False compromise:** The spec treats keeping the store schema unchanged and being able to audit what was checked as a trade-off. Supported Claims get the fixed reason `every Detail stated in Evidence`, so a run keeps no record of which Details a passed Claim was split into. That makes the Finding 1 failure (too few Details) invisible in stored runs and over MCP. It shows up only in eval false-accept counts.
- **Proposed resolution:** use the pattern the spec already uses: code writes the reason. Make the supported reason `every Detail stated in Evidence: <d1>; <d2>; ...`. The schema, store, MCP tools and Report shape stay unchanged; only the reason string gets longer.
- **Secondary liabilities:** stored reasons get longer; any test or fixture asserting the exact supported reason string has to change; reasons for dropped Claims may clutter the Report footer.

### Finding 3 (Nit): a single holdout sample
- **Affected scope:** Implementation Decisions, "Ship gate"; stories 25 and 26.
- **False compromise:** The spec treats "the bar can't move after I see the result" as requiring exactly one holdout sample. Committing to the rule in advance is what guards against moving the bar; taking a single sample is a separate choice. The spec does not pin the decoding temperature or seed for the local Critic. If that model is not deterministic, a single run against 23/78 and 2/29 can pass or fail on noise, particularly on the false-reject side, where one Claim shifts the rate by about 3.4 points.
- **Proposed resolution (Preliminary Action):** commit to the procedure before running. Either pin temperature 0 or a fixed seed for the Critic during the eval and state it in the spec, or fix N holdout runs in advance with the prompt frozen and use the worst run against the bar.
- **Secondary liabilities:** N runs multiply wall-clock time; `make eval` runs all models, so the gate may need a qwen-only command or the free-tier cap gets used N times; pinning temperature 0 means the live run must use the same decoding setup, or the two drift apart.

Not raised (not false compromises): the 2048-token cap with truncation counted as unsupported; deferring the numbers-in-Evidence pre-check; a full revert on a holdout miss.

Not checked: code, tests or eval results files; whether the local Critic already runs at temperature 0; qwen3.5:9b's baseline false-reject count. Main risk: Finding 1.

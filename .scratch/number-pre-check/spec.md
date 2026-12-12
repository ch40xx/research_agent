# Spec: Number pre-check in the evidence guard

Status: ready-for-agent
Milestone: the last of Project 2. Project 2 is done when this milestone's PR is merged with its holdout result in README, whether the gate passes or misses (on a miss the PR carries the negative result, not the code).

References:
- Decision: [ADR-0022](../../docs/adr/0022-number-pre-check-in-the-guard.md)
- Terms (Watch, Report, Claim, Draft, Evidence, Verdict, Label, Critic, Researcher, Watcher, Seed, Discovery, Release, Highlights): [GLOSSARY.md](../../GLOSSARY.md)
- Labelling rubric: [ADR-0021](../../docs/adr/0021-labelling-rubric-contradicted-vs-missing.md), [evals/LABELLING.md](../../evals/LABELLING.md)
- Previous gate and its miss: [ADR-0019](../../docs/adr/0019-critic-marks-details-code-derives-verdict.md), [critic-details spec](../critic-details/spec.md)
- Baseline: [critic-holdout-20261212T100139Z.json](../../evals/results/critic-holdout-20261212T100139Z.json)

Words used here beyond the glossary:
- **Guard**: the code step between the Researcher and the Critic. It rejects a Claim whose Release tag is not in the window (*tag not in window*), whose Source this branch never fetched (*source not shown*), or whose Evidence is not in that Source (*evidence not found*).
- **Revision round**: rejected Claims go back to the Researcher with their reasons, up to 2 rounds (the existing limit). A rejected Claim is *dropped* (and stays dropped if it is still rejected after the last round); one the Researcher leaves out of its revision is *withdrawn*.
- **False accept (FA)**: a row labelled partly supported or unsupported that is scored supported. **False reject (FR)**: a row labelled supported that is scored anything else. "Not supported" below means labelled partly supported or unsupported.

## Problem Statement

The local Critic (qwen3.5:9b) scores 129 of the 147 holdout rows labelled not supported as supported. A main cause is an added version: in the Critic Details holdout, 8 of 10 remaining false accepts were a version the Evidence didn't state (ADR-0019). The Researcher names a version the Evidence doesn't state in 55 of 81 fresh first Drafts, and the rubric never calls such a Claim supported (ADR-0021). Prompt changes did not stop the 9B Critic from letting the version through (ADR-0019). As a result, Reports reach the Watcher with Claims citing versions and counts that no Source states.

## Goal

Goal: one holdout run of qwen3.5:9b with the pre-check in front of the Critic gives **FA ≤ 64/147 and FR ≤ 3/43** (baseline FA 129/147, FR 0/43). FA ≤ 64 asks whether the pre-check at least halves false accepts. FR ≤ 3 leaves room for about one reject from the rule (dev: 1 of 45 supported rows flagged) plus label noise, the same allowance the Critic Details gate used. The bars are set before any holdout outcome is read.

## Solution

A deterministic check in the guard: every number written in digits in a Claim must appear in its Evidence as a complete number. A Claim that fails goes back to the Researcher in the revision round with the missing numbers named, and costs no Critic call. The Critic eval applies the same check first: a row that fails is scored unsupported with no model call, and every other row gets the Critic's Verdict.

The code stays only if the gate passes. On a pass, one live backfilled week shows what the check costs in revisions and dropped or withdrawn Claims (informational, no bar). On a miss, the code is reverted on the branch and the negative result is published.

## Alternatives Considered

- Downgrade a supported Verdict after the Critic: same scores, but every Claim costs a Critic call. Rejected.
- List the missing numbers in the Critic prompt: the model still decides, so there is no guarantee; ADR-0019 showed the 9B Critic ignores such lines. Rejected.
- Check dotted versions only: on dev it catches 73 instead of 76 of 117 not-supported rows, flags the same 1 of 45 supported rows, and misses bounds like `<10`. Rejected.
- A different Critic model. gemma4:12b is no better (holdout FA 124/147). The hosted eval model is far stricter (FA 16/147, FR 1/43, but 7 parse failures), but the project runs locally by default (ADR-0011) and that model is free and rate-limited; making a hosted Critic the default is its own decision. Not this milestone; listed in Known limits.
- Fix the Researcher so it stops naming versions: the root cause on the Researcher side, but a gate should test one change. Left open and listed in Known limits.

## User Stories

### Guard

1. As a Watcher, I want a Claim that cites a number its Evidence doesn't state never marked supported, so that a Report doesn't cite versions or counts no Source gives.
2. As a Watcher, I want the check done in code, not by the Critic, so that it holds every time and costs no model call.
3. As a Watcher, I want every number written in digits checked, not only dotted versions, so that counts and bounds like `<10` are covered too.
4. As a Watcher, I want a number to match only as a complete number, so that `1.8` in a Claim is not stated by `1.8.3` in the Evidence, and `3` is not stated by `13`.
5. As a Watcher, I want a number attached to letters in the Evidence to still match (`v1.8.2` states `1.8.2`; `alpha.3` states `3`; `langchain-core==1.8.3` states `1.8.3`), so that the check doesn't reject a Claim over formatting.
6. As a Watcher, I want a sentence-final period after a number ignored, so that `1.6.2.` in a Claim means `1.6.2`.
7. As a Watcher, I want a comma between digits ignored on both sides (`1,000` matches `1000`), so that thousands separators don't cause rejects.
8. As a Watcher, I want the guard's existing text normalisation (case, quotes, dashes, Markdown) applied before the number check, so that the two checks never disagree on what the text says.
9. As a Researcher in a revision round, I want the rejection reason to name each missing number, so that I know what to cut or how to rewrite the Claim.
10. As a Researcher, I want the existing revision loop and its limit to apply to a pre-check rejection, so that a Claim I cannot fix ends dropped or withdrawn like any other.
11. As a Watcher, I want the number check to run only on a Claim that passes every existing guard check, so that each rejection gives one reason and the existing reasons keep priority.
12. As a Watcher, I want Discovery Claims checked the same way, so that no branch can cite unstated numbers.
13. As a Watcher, I want a pre-check rejection stored, logged and shown like any other guard rejection, so that the store, the MCP server and the Report need no new format.

### Critic eval

14. As a Watcher running the Critic eval, I want each row checked by the pre-check before the Critic is called, so that the eval scores what the pipeline does.
15. As a Watcher, I want a row that fails the pre-check scored unsupported with no model call, so that the eval is cheaper and the hosted model's daily cap lasts longer.
16. As a Watcher, I want the results file to say how many rows the pre-check rejected, overall and among rows labelled supported, so that I can split an FA/FR change between the code and the Critic.

### Gate and publication

17. As a Watcher, I want the gate run exactly as the Ship gate section says, once, so that the bar can't move after I see the result.
18. As a Watcher, I want the number rule never run on holdout rows except inside the gate run, and tuned on dev only, so that a pass isn't explained by peeking at the scored rows.
19. As a Watcher, I want gemma4:12b and the hosted model run in the same holdout eval, so that README can show all three next to their baselines. Only qwen3.5:9b is gated.
20. As a Watcher, I want a miss published as a negative result (ADR rejected, results file, README line, learnings), so that a miss still closes Project 2.
21. As a Watcher replaying a recorded run offline, I want the committed replay fixture re-recorded only after a gate pass, so that a miss costs no re-recording.
22. As a Watcher, I want one live backfilled week run with the check after a pass, compared with the same week's stored run, so that I can see what the check costs in revisions, dropped or withdrawn Claims and Researcher calls. The holdout eval can't see the revision loop.
23. As a Watcher, I want that live week written to a copy of the store, so that the week's stored run (the source of labelled rows) is never replaced.
24. As a Watcher, I want every rate in README taken from a file in `evals/results/`, so that no number on the front page is unsourced.
25. As a Watcher, I want README's Known limits to list the problems Project 2 leaves open, so that they are recorded on the front page.

## Implementation Decisions

- **The number rule** is one pure function in the guard module: given a Claim's text and its Evidence, it returns the Claim's numbers that the Evidence doesn't state, in Claim order with duplicates removed (empty means pass). It reuses the tokenizer from the Critic Details code (tag `critic-details-miss`): normalise the text as the guard does, remove every comma that sits between two digits, then take each maximal run of digits with optional `.digits` groups. A number is stated when it is one of the Evidence's tokens. Measured on dev only (162 rows), this rule flags 76 of 117 not-supported rows and 1 of 45 supported rows (a Claim naming `langgraph 1.2.19` that its Evidence doesn't state; the rubric would not call it supported, so its model label is probably wrong; the label stays, the rubric is frozen). Measuring it needs no model calls.
- **The guard step in the branch graph** runs the number rule on a Claim only when the existing guard checks found nothing (the existing guard function keeps its signature and reasons). A failure goes through the existing reject path: status dropped, rejected by `guard`, a check with result `unsupported`, and the reason text `numbers not in evidence: ` followed by the missing numbers as tokens, joined by `, ` (e.g. `numbers not in evidence: 1.8.2, 10`). The guard's `guard_rejected=` log count includes these rejections. The revision turn gets no new block: the reason carries what the Researcher needs. Discovery Claims are checked the same way.
- **The Critic eval** applies the number rule (imported from the guard module) to every row of the chosen split before the per-model scoring loop. Rows that fail get the outcome `unsupported` without a model call and never enter the checkpointed loop. Only passing rows go to the Critic, under the existing checkpoint stamp, which stays as it is: the Critic prompt is unchanged, so a checkpointed Critic outcome is what a new run would compute. Each row's outcome is the pre-check's if it failed, otherwise the Critic's, in set order; scoring is unchanged.
- **The results file** gains a top-level `pre_check` field: `{"rejected": k, "rejected_supported": m}`, over the split's rows, where `rejected_supported` counts rows labelled supported that the rule rejected. It is the same for every model; with no rejections it is `{"rejected": 0, "rejected_supported": 0}`.
- **No flag** turns the pre-check off; the baseline results file already holds the numbers without it.
- **Existing tests whose fake data trips the rule**: some fakes pair a Claim containing digits with Evidence that lacks them (the eval tests' labelled-set helper writes `claim r1` with Evidence `ev`; black-box 06 uses Claims `claim-v<tag>` with a fixed Evidence). The builder changes only that fake data (e.g. put the same token in the Evidence) so each test still tests what it did, never its assertions; black-box folders may be edited this way and the tester judges each edit.
- **Replay fixtures during the build**: if the thin-run replay test breaks (a recorded Claim now rejected, so its revision call is missing from the recording), it is marked as an expected failure with a reason pointing to Ship gate step 4; the fixture is not edited. "Green" means every other test passes. The eval replay test is keyed by model and row, so it never misses; its expected scores are computed by applying the pre-check first (two fixture rows fail it), and its fixture is not re-recorded.
- **Scope**: the guard module (the rule), the branch graph's guard step, the eval module, their tests, and the fake data above. No other module changes.

### Ship gate (run by Claude after the tickets are green)

1. Confirm nobody has run the number rule on holdout rows (so far only the baseline's totals have been seen). Record the branch head; the results file's git block records it too.
2. Run the holdout eval once: `make eval` (holdout split, the three models in the Makefile's `EVAL_MODELS`). If the hosted model hits its daily cap, rerun the same command: it resumes from the checkpoints and is still the one run, whichever model was interrupted. Only qwen3.5:9b's counts are compared with the bar.
3. **Pass** when qwen3.5:9b has FA ≤ 64/147 and FR ≤ 3/43; otherwise **miss**. On a miss: commit the results file, tag the branch head `number-pre-check-miss`, and revert this milestone's changes to source, tests and fixtures on the branch. Keep the results file. Mark ADR-0022 rejected with the numbers; add a README line, learnings and PROGRESS; open the PR. Skip steps 4 and 5.
4. On a pass: if the thin-run replay test is marked, re-record it (`make record-fixture`) and remove the marker. Mark ADR-0022 accepted with the numbers.
5. Live week: copy the store file, and copy the local Report `reports/agent-frameworks/2026-12-09.md` aside (gitignored; the run overwrites it; restore it afterwards). Run the agent-frameworks Watch for end date 2026-12-09 into the store copy: `RESEARCH_AGENT_DB=<copy> uv run --env-file .env research-agent run watches/agent-frameworks.toml --end-date 2026-12-09`, and check the log shows no missing-API-key search errors. Compare that week's run in the copy with the original store's run, from the store: Claims per final status (claims table, latest version per Claim), guard rejections by reason and Critic rejections (checks table), revision rounds (highest Claim version minus 1, a lower bound: a round that only withdraws bumps no version), Researcher calls (the run's usage list, role researcher, excluding the Highlights calls on the merge branch), and whether Highlights is empty (the Report). The copy is not committed. The result is informational and does not block the PR; its numbers go into README next to the "Researcher states versions" limit.
6. Update README (rates from the results file, the pre-check in the pipeline description, Known limits: the hosted eval model as a possible default Critic, the Critic's leniency on added reasons and scope words, the Researcher stating versions, Discovery covering Seed projects via third-party sites, the `write_audit` row order, the small-number limit below), learnings, PROGRESS (Project 2 done), and open the PR.

## Risks and Mitigations

- **More revisions and withdrawn Claims in live runs** (likely: 55 of 81 first Drafts name an unstated version). Measured by the live week and reported in README. Reports keep showing the version: each Claim already renders under its Release's tag heading.
- **Small numbers pass too easily**: a date, PR number or prerelease suffix in the Evidence (`#3`, `alpha.3`, `2026-12-09`) states `3`, `12` or `9`. Accepted; listed in Known limits.
- **False rejects from formatting**: numbers written as words ("three") or with leading zeros. Accepted; revision can rewrite the Claim. Not measured as a problem on dev (1 of 45 supported rows flagged, and that one is a version).

## Testing Decisions

- A good test drives behaviour through the public seams and asserts what a Watcher or Researcher sees: the reason text, a Claim's stored status and checks, the revision turn's content, the eval's results file. It never asserts on internal regexes or helper names.
- **Seam 1, the number rule (pure function):** table-driven unit tests over the examples in stories 4-7 plus: duplicates reported once, Claim order kept, no numbers means pass, a Claim number absent from Evidence that has other numbers fails. Prior art: the guard's unit tests for evidence matching and Release matching, and the tokenizer tests at tag `critic-details-miss`.
- **Seam 2, the branch graph with fake LLM and web:** a Claim with a missing number is rejected by the guard with the exact reason text, the Critic is never called for it, and the revision turn shows the reason; a revised Claim without that number reaches the Critic; a Claim whose Evidence is not found gets only the evidence-not-found reason; a Discovery Claim is checked too; a Claim naming the Release's tag that its Evidence doesn't state is rejected. Prior art: the existing black-box graph tests with scripted fakes (tickets 02b, 05, 09 of Watch v1).
- **Seam 3, the Critic eval with a fake LLM:** a row that fails the pre-check makes no model call and scores unsupported; the results file carries the `pre_check` counts (zero when nothing fails); a passing row is scored from the Critic as before. Prior art: the existing eval tests (ticket 13 of Watch v1) with a fake LLM.
- Unit tests make no network calls.

## Out of Scope

- Any change to the Critic prompt, the Researcher prompt or the revision turn's wording.
- Numbers written as words, leading zeros, unit conversion, and dates in other formats.
- Shuffling `write_audit` rows, Discovery's third-party URL filter, a stronger local Critic: listed in README Known limits instead.
- A flag to turn the pre-check off.
- Any new label, rubric change or audit. The rubric is frozen (ADR-0021).

## Further Notes

- The live week makes real Researcher calls (Ollama) and web calls (GitHub, Tavily). The Watcher gave the OK for the whole milestone on 2026-12-12.

## Addendum (2026-12-12): the Claim's own Release version counts as stated

Decision: [ADR-0023](../../docs/adr/0023-own-release-version-counts-as-stated.md). The live week showed all 15 number rejections were the Claim's own Release version, which the guard already verifies.

- **The rule** gains the matched Release: a Claim number that is one of the tokens of the matched Release's tag or title counts as stated, but only when the Evidence was checked against that Release's notes (the Claim's Source is one of the branch's Release pages). Otherwise nothing changes: an invented tag is rejected first (tag not in window), Discovery gets no allowance, and every other number must be in the Evidence.
- **Labelled rows** gain two optional fields: `release_tag` (the tag only: the store keeps no Release title; in the pipeline the guard passes both tag and title) and `from_release_notes` (bool). Export fills them for new rows; existing rows are backfilled from the store by Claude. The eval passes them to the rule; a row without them gets no allowance.
- **Rubric**: one line in `evals/LABELLING.md` (ADR-0023). Every holdout row whose only unstated number was its own tag version is relabelled blind under it: 85 model rows by fresh labelling subagents (≤ 25 per subagent, opaque keys, shuffled), 22 by the Watcher.
- **Gate 2** (set before the run): one holdout run of qwen3.5:9b on the relabelled holdout, false-accept rate ≤ 43.5% and false-reject rate ≤ 7.0%. On a miss, revert only ticket 03 and mark ADR-0023 rejected. On a pass, re-record the thin fixture if its test breaks, rerun the live week the same way as before, and update README, ADR-0023, learnings, PROGRESS.

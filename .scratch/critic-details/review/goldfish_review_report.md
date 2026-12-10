Status: resolved (round 1 auto accept: all PROPOSE FIX applied; Issue 6 contested; Issue 18 and the `;` part of 19 declined. Round 2 auto accept: all R2 fixes applied; section order and inline `shortcut:` declined. Round 3 auto accept: all R3 fixes applied; R3-3 (bar vs label noise) escalated, bar unchanged at 2/29 pending the Watcher; R3-4 contested; section order and wall-clock line declined. Round 4 auto accept: all R4 Majors and Nits applied; section placement declined. Round 5 (cap): all Majors and most Nits applied; loop ended accepted at cap)

# Goldfish Annotated Review Report

**Target:** `.scratch/critic-details/spec.md` (full file)

Findings from Stage 7 round 1 (`critic_report.md`), merged with the open findings from Stage 5 (`zoom_out_report.md`) and Stage 6 (`comprehension_report.md`) where they overlap. The ids in brackets point back to the raw findings.

Facts checked for this resolution:
- Holdout composition (`evals/labelled.jsonl`, split=holdout): 107 rows. 29 supported (all real). 78 not supported: 46 real partly_supported, 16 perturbed partly_supported, 16 perturbed unsupported. Every unsupported row is a perturbed copy.
- Dev: 51 rows. 14 supported; 37 not supported (19 real partly_supported, 10 perturbed partly_supported, 8 perturbed unsupported).
- Baseline holdout (`evals/results/critic-holdout-20261210T143358Z.json`): qwen3.5:9b FA 43/78, FR 0/29; gemma4:12b FA 35/78, FR 0/29; muse-ember FA 6/78, FR 4/29, 6 parse failures. `headline: null` (audit 22/30, needs 27/30).
- No per-row outcomes are stored, so the 43 false accepts can't be split into real vs perturbed.
- Sampling: `LLMClient.chat` defaults to `temperature=0.0` (`llm/client.py:111`); the eval also sends `seed=0` (`evals.py:24,45`); the run sends no seed.
- Truncation: the client logs `finish_reason` and warns `llm_truncated` on `length` (`llm/client.py:155-188`). A structured reply cut off mid-object is unclosed JSON, so it can't validate against `CriticReply`. `ChatResult` doesn't carry `finish_reason`.
- Tests that script the Critic with a `Verdict` reply: bb 02b, 03, 05, 06, 08, 09, 14, 17, plus `test_graph.py`, `test_highlights.py`, `test_evals.py`. bb 01, bb 12, `test_llm_client.py` and `test_replay.py` use `Verdict` only as a generic schema or a comment and are unaffected.
- Footer: `- {c.text}: {c.last_reason} ({who})` (`report.py:80`); a newline inside a Detail would break the bullet.
- Critic timeout 120 s and context 4096 (`.env.example`).

## Prioritized Findings & AI Suggestions

### [Issue 1] [`structural`] - Severity: Blocker
*   **Affected Scope:** whole document (Alternatives)
*   **Discrepancy Description:** No Alternatives Considered section; ADR-0019's options are only linked. [structural-1-1, design-1-7]
*   **Rationale:** The feature-spec standard fails a spec that proposes one path without the rejected alternatives and their reasons.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. The design reviewer also points out one alternative that was never weighed: gemma4:12b (local, already evaluated: FA 35/78, FR 0/29, still far above the bar).
*   ***Proposed Edit:***
    *   Location: new `## Alternatives Considered` after Implementation Decisions.
    *   Change: one bullet per option with its reason: hosted Critic; gemma4:12b local Critic (35/78 FA, short of the bar on its own; the Detail prompt can be tried on it later); numeric pre-check in the Evidence (deferred); stricter prompt only (the prompt is still tuned in the dev runs, but the rule stays in code); two-call split; Researcher-supplied Details; Critic-written reason.

### [Issue 2] [`design`, `zoom_out`, `inventive_catalyst`, `comprehension`] - Severity: Major
*   **Affected Scope:** Solution; Implementation Decisions > Reply shape, Verdict rule
*   **Discrepancy Description:** The same model chooses the Details and marks them. A Detail list that leaves out the added version, reason or scope word gives `supported`, and nothing records which Details a supported Claim was checked on. [design-1-1, IC-1, IC-2, comprehension-3]
*   **Rationale:** It moves the leniency from the Verdict into the split. It also can't be diagnosed afterwards.
*   ***AI Suggestion:*** PROPOSE FIX (design addition: needs the Watcher's decision)
*   ***Justification:*** Valid, and it is the main risk all four reviewers name. Cheapest code-side fix that keeps one call:
    - (a) **Coverage check in the Verdict rule:** every version- or number-like token in the Claim (a run of characters containing a digit, e.g. `v1.8.2`, `0.25`, `3`) must appear inside at least one Detail's text. A missing token gives at best `partly_supported`, with `not checked: <token>` added to the reason. Reasons and scope words stay prompt-only. That limit is marked `shortcut:` in the spec.
    - (b) **The supported reason lists the Details:** `every Detail stated in Evidence: <d1>; <d2>`. No store change.
    - **Rejected:** requiring each Detail to be a verbatim span of the Claim. Reasons and scope words are rarely contiguous, which would push up false rejects against a 2/29 bar.
*   ***Proposed Edit:***
    *   Location: Verdict rule bullets, Out of Scope, ADR-0019.
    *   Change: add (a) and (b) to the Verdict rule; add a Risks bullet; add a line to ADR-0019.

### [Issue 3] [`zoom_out`, `design`, `structural`, `style`, `comprehension`] - Severity: Major
*   **Affected Scope:** Ship gate; Fixtures; Testing Decisions (known-failing replay test); stories 25-26
*   **Discrepancy Description:** The order of build, gate and fixtures is undefined. "Revert" has no scope. The new Critic could merge before it passes. Story 26 and step 3 disagree (README line, verbs). [zoom-2, design-1-5, structural-1-4, style-1-1, style-1-2, comprehension-4, design n3]
*   **Rationale:** A miss would leave code, tests and fixtures in mixed shapes, and burn the free-tier cap twice.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. The gate runs on the unmerged branch.
*   ***Proposed Edit:***
    *   Location: Ship gate, Fixtures, the Testing Decisions replay bullet, story 26, Solution's last sentence.
    *   Change: one ordered list.
        1. Build tickets go green on `cycle/critic-details`. The offline replay test is marked expected-fail with reason "thin fixture predates CriticReply".
        2. Up to 3 dev runs.
        3. One holdout run.
        4. On a pass: re-record both fixtures, remove the expected-fail, open the PR.
        5. On a miss: the code is not merged. A PR carries only the dev and holdout results files, ADR-0019 marked rejected with the numbers, and a README line.
        Story 26 and the Solution point to this list, and use one verb: "commit".

### [Issue 4] [`zoom_out`] - Severity: Major
*   **Affected Scope:** Problem Statement; Ship gate
*   **Discrepancy Description:** The bar is measured on labels that failed the audit twice (22/30); every results file has `headline: null`; the spec doesn't say so. [zoom-1]
*   **Rationale:** ADR-0005 withholds a headline below 27/30. The spec must say what the bar reads.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Valid. The bar compares two Critics on the same model-checked labels, which is a relative measure and doesn't need the headline.
*   ***Proposed Edit:***
    *   Location: Problem Statement, Ship gate.
    *   Change: "The bar reads `results["qwen3.5:9b"]` from the results file, not `headline`, which stays null because the label audit failed (22/30). Both Critics are scored on the same labels, so the comparison holds even though no absolute rate is published."

### [Issue 5] [`design`, `style`, `comprehension`] - Severity: Major
*   **Affected Scope:** Problem Statement; story 25; Ship gate
*   **Discrepancy Description:** No baseline false reject; no rationale for 23/78 and 2/29; "29" unexplained; "passing" and the rates are not defined for three Verdict values. [design-1-2, style-1-3, comprehension-1, comprehension-2]
*   **Rationale:** The bar can't be judged without them.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Proposed Edit:***
    *   Location: Problem Statement, Ship gate.
    *   Change: "Only `supported` reaches the Report. Partly supported counts as not supported everywhere (watch-v1). False accept = a not-supported row the Critic rules supported, out of 78; false reject = a supported row the Critic rules otherwise, out of 29. Baseline qwen3.5:9b: 43/78 and 0/29. The bar (≤ 23/78, ≤ 2/29) asks for roughly half the false accepts and allows at most 2 good Claims lost. It was set by the Watcher before any run."

### [Issue 6] [`design`] - Severity: Major
*   **Affected Scope:** line 9; ADR-0019 paragraph 2; prompt bullet
*   **Discrepancy Description:** The holdout may be contaminated if the Detail categories came from reading holdout misses. [design-1-4, zoom n6]
*   **Rationale:** That would break the dev/holdout separation.
*   ***AI Suggestion:*** CONTEST
*   ***Justification:*** No row outcome was read; none is stored (results files hold counts only). The categories come from the labelling protocol: `evals/README.md` line 10 (perturbations: "wrong version, swapped feature, overstated scope") and the README's definition of partly supported ("adds a version, a reason or a scope word"). Both predate this spec. The spec should still say so, and replace the uncounted "most" with the label composition.
*   ***Proposed Edit:***
    *   Location: Problem Statement.
    *   Change: "Of the 78 not-supported holdout rows, 62 are partly supported (46 real drafts, 16 perturbed copies) and 16 are perturbed unsupported copies. The Detail categories come from the labelling protocol (`evals/README.md`), not from holdout outcomes, which are not stored."

### [Issue 7] [`zoom_out`, `design`] - Severity: Major
*   **Affected Scope:** Prompt bullet
*   **Discrepancy Description:** The guidance makes Details single words ("B", "feature A"), so a swapped-feature Claim passes. [zoom-4]
*   **Rationale:** Swapped feature is one of the three perturbation types.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Proposed Edit:***
    *   Location: Prompt bullet.
    *   Change: "Each Detail is a short statement about the Claim's subject (who changed what, which version, why, how widely), not a bare word. Every version or number, reason and scope or quantity word in the Claim must sit inside some Detail."

### [Issue 8] [`structural`, `style`, `zoom_out`, `design`] - Severity: Major
*   **Affected Scope:** Implementation Decisions; GLOSSARY
*   **Discrepancy Description:** The spec changes watch-v1 Interfaces (Critic reply `{verdict, reason}`, line 256; Graph bullet, line 99) and the Critic and Verdict glossary entries without naming the amendments. The function, module, type names and reason strings are not pinned. [structural-1-3, style-1-6, zoom-5, design n1, n2, structural n6]
*   **Rationale:** watch-v1 says a ticket must not change Interfaces silently. Testers need pinned strings.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Proposed Edit:***
    *   Location: new `## Interfaces` section.
    *   Change: the reply schema; `research_agent.claims.verdict_from(details: list[MarkedDetail], claim: str) -> Verdict`; the exact reason strings; "Amends watch-v1 Interfaces > Model replies > Critic and Graph > Critic, and GLOSSARY Critic ('the agent that marks each Detail of a Claim against its Evidence') and Verdict ('the ruling code derives from the Critic's marks'). Amended on a pass; untouched on a miss."

### [Issue 9] [`structural`, `design`] - Severity: Major
*   **Affected Scope:** whole document (Risks)
*   **Discrepancy Description:** No Risks & Mitigations section. Uncovered: fewer supported Claims and Highlights; summary drop rate; one-Claim margin and dev noise; model text in the reason breaking the footer; timeout and context. [structural-1-2, design-1-3, design-1-6, design-1-7, zoom n7, design n4]
*   **Rationale:** Required by the standard; several of these are real.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Proposed Edit:***
    *   Location: new `## Risks & Mitigations`; Further Notes lines move into it.
    *   Change: bullets:
        - the Critic leaves out a Detail → Issue 2 checks, plus the `shortcut:` limit;
        - stricter → fewer Highlights → the FR bar; accepted;
        - summaries dropped more often → accepted, unmeasured; check survival on the re-recorded thin run and note it in the PR;
        - one-Claim margin → temperature 0 in run and eval, seed 0 in eval; a known limit; no re-run rule;
        - dev has 14 supported rows → FR on dev is a smoke signal only;
        - a Detail with a newline or markdown → code collapses whitespace in each Detail before writing the reason;
        - longer reply → 2048-token cap, 120 s timeout and 4096 context unchanged; truncation and timeouts count as unsupported and so show up as false rejects in the dev runs.

### [Issue 10] [`zoom_out`] - Severity: Major
*   **Affected Scope:** Testing Decisions, migrated tests list
*   **Discrepancy Description:** The list misses bb 05, 06, 09 and 14, and wrongly includes 01. [zoom-3]
*   **Rationale:** Unaudited edits to black-box suites.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Proposed Edit:***
    *   Location: Testing Decisions bullet.
    *   Change: "bb 02b, 03, 05, 06, 08, 09, 14, 17; `test_graph.py`, `test_highlights.py`, `test_evals.py`."

### [Issue 11] [`design`, `comprehension`] - Severity: Major
*   **Affected Scope:** stories 11-12; line 66; Seam 1
*   **Discrepancy Description:** Model-error, invalid and truncated replies have no tests, and truncation detection is implicit. [design-1-8, comprehension-5]
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** The mechanism already holds: a reply cut off mid-object is unclosed JSON and fails `CriticReply` validation. `ChatResult` has no `finish_reason`, so an explicit check would widen the LLM port for no gain. Say so, and test it.
*   ***Proposed Edit:***
    *   Location: line 66, Seam 1.
    *   Change: state the mechanism; add Seam 1 cases for a model error, a reply that isn't valid JSON, and a cut-off JSON reply, each → unsupported with the pinned reason.

### [Issue 12] [`style`] - Severity: Major
*   **Affected Scope:** Problem Statement, line 9
*   **Discrepancy Description:** "as if it were checked" and the misquote of ADR-0010. [style-1-4]
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Proposed Edit:*** "Such a Claim reaches the Report as supported. The Critic's false-accept rate, not the Evidence guard, is the gap (ADR-0003, ADR-0004)."

### [Issue 13] [`style`] - Severity: Major
*   **Affected Scope:** story 14
*   **Discrepancy Description:** "a hostile Claim can't steer its own check" overclaims. [style-1-7]
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Proposed Edit:*** "…so that the Claim reaches the Critic as data inside JSON, not as instructions."

### [Issue 14] [`comprehension`] - Severity: Major
*   **Affected Scope:** throughout (terms)
*   **Discrepancy Description:** Many project terms are undefined; the glossary has no path. [comprehension-6]
*   ***AI Suggestion:*** PROPOSE FIX (partial)
*   ***Justification:*** A human reader of this spec has the glossary and watch-v1. Link both instead of copying definitions. Copying them only to satisfy a zero-context reader would duplicate the glossary.
*   ***Proposed Edit:***
    *   Location: line 5.
    *   Change: markdown links to `GLOSSARY.md`, `../watch-v1/spec.md`, ADR-0019 and `evals/README.md`; "Terms not defined here are defined there."

### [Issue 15] [`zoom_out`] - Severity: Nit
*   **Affected Scope:** Seam 2
*   **Discrepancy Description:** The stale-stamp test duplicates `tests/test_evals.py:160`.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Proposed Edit:*** delete "A checkpoint row stamped with the old hash is not reused."

### [Issue 16] [`structural`] - Severity: Nit
*   **Affected Scope:** type-shape block
*   **Discrepancy Description:** `# extra="forbid"` is a comment, not config.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Proposed Edit:*** `model_config = ConfigDict(extra="forbid")` in both classes.

### [Issue 17] [`style`] - Severity: Nit
*   **Affected Scope:** terminology throughout
*   **Discrepancy Description:** "Verdict rule" has three names; parse-failure terms are mixed; "revision limit" vs "revise limit"; "Seam 2" names two things; "about half"; figures of speech; the checkpoint cause and effect is reversed.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Proposed Edit:*** use "the Verdict rule" and "a reply that doesn't validate" throughout; rename the seams to "Run seam" and "Eval seam"; "more than half"; rewrite the checkpoint line as "A model error stops the eval; a rerun resumes from the checkpoint, which keeps rows scored under the same prompt hash."

### [Issue 18] [`design`] - Severity: Nit
*   **Affected Scope:** eval scoring of zero Details
*   **Discrepancy Description:** A zero-Details reply counts as a correct reject on not-supported rows.
*   ***AI Suggestion:*** DECLINE
*   ***Justification:*** The FR bar catches a Critic that returns empty lists. Scoring it differently in the eval than in the run would break "the eval measures the Critic that runs".

### [Issue 19] [`design`, `style`, `comprehension`] - Severity: Nit
*   **Affected Scope:** remaining nits (`;` ambiguity, eval models unnamed, a resumed run counting as one, "Unchanged" duplicated, "the ticket", lesson link, line 104 hedge, persona names)
*   ***AI Suggestion:*** PROPOSE FIX for the cheap ones; DECLINE `;` escaping (the reason is for humans and the revision turn, never parsed).
*   ***Proposed Edit:*** name the three eval models; "a run that stops on the cap and resumes is the same single run"; keep the Unchanged list only under Out of Scope; drop the "lesson" reference and say the mechanism; drop the hedge in line 104.

---

# Round 2

Facts checked: `guard.normalise()` (NFKC, lowercase, quotes, dashes, links, markdown symbols, whitespace) exists at `guard.py:19`. Only `tests/test_evals.py` (`EVAL_TAPE`, the test near line 273) replays the committed eval fixture; bb 13 records its own tapes in a temp dir. The eval checkpoint (`evals/results/critic-<split>.checkpoint.jsonl`, `cli.py:142`) keeps each row's Verdict value only; `eval critic --record DIR` keeps every raw reply. Both audits scored 22/30 (`evals/audit_result.json`, `evals/audit-1_result.json`). The user resolved audit disagreements to model labels (PROGRESS, commit cf739cc).

### [R2-1] [`design`] Major: token check without normalisation
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Proposed Edit:***
    - Tokens are taken from `normalise()`d text (Claim and each Detail).
    - Strip set: `` .,;:()[]"'`!? ``. A trailing `'s` and a leading `v` are removed, and `,` inside digits is dropped (`1,000` → `1000`).
    - A Claim token is covered if it equals a token of some Detail (whole-token match, not substring).
    - Unit cases for each form.
    - A tokeniser bug found in a dev run may be fixed before the next dev run (it counts toward the 3); the Verdict logic stays frozen.

### [R2-2] [`design`, `style`] Major: line 126 wrong; a timeout stalls the gate
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Proposed Edit:***
    - Risks: in the eval, a cut-off reply is a parse failure (wrong in both rates, so it can cost false accepts too), and a timeout stops the run.
    - Pre-register: a holdout run that can't finish because the same row keeps failing counts as a miss.

### [R2-3] [`design`] Major: label noise and the watch-v1 departure
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Proposed Edit:*** Risks entry:
    - labels may be wrong on both sides (each audit 22/30);
    - this spec departs from watch-v1's "relabel" step: the Watcher resolved the audit disagreements to the model's labels;
    - a miss caused by a wrong label is still a miss.

### [R2-4] [`design`] Major: eval fixture before the gate
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Proposed Edit:*** The `test_evals.py` test that replays the committed eval fixture is expected-fail alongside the thin-fixture tests, and both expected-fails are removed in the pass step. Eval-seam tests record their own replies in a temp dir (as bb 13 does).

### [R2-5] [`design`] Major: story 4 overpromises
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Proposed Edit:*** Story 4 covers Claims whose text names the wrong project, feature or version. Filing under the wrong `release_tag` goes to Out of Scope (the Critic doesn't see the tag).

### [R2-6] [`structural`] Major: glossary amendment inconsistent
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Proposed Edit:*** The amendment list adds:
    - a **Verdict rule** term: "The fixed rule in code that turns the Critic's marks on one Claim into a Verdict".
    - **Verdict:** "The ruling on one Claim: supported, partly supported or unsupported. The Verdict rule gives it from the Critic's marks; a failed Critic call gives unsupported".
    - **Label:** "The ground-truth value (supported, partly supported or unsupported) for one Claim in the eval set, given by the blind labeller or by the Watcher".

### [R2-7] [`style`] Major: shortcut trigger unobservable
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Proposed Edit:*** Dev runs add `--record <scratch dir>`. The Watcher reads the recorded replies of the dev false accepts; an omitted reason or scope word there is the trigger. Line 11 becomes "the baseline run kept no per-row replies".

### [R2-8] [`style`] Major: story 9 overpromises
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Proposed Edit:*** "…so that the Critic can't pass a Claim by leaving a version or number out of its split."

### [R2-N] Nits
*   ***AI Suggestion:*** PROPOSE FIX for all except:
    - section order (structural n3): DECLINE. Interfaces before decisions reads fine; watch-v1's order isn't a rule.
    - `shortcut:` inline (style/structural): DECLINE. It's the project's own convention (CLAUDE.md).
*   ***Proposed Edit:***
    - Ship gate becomes an H3;
    - one name, "**Coverage check**", defined in Interfaces;
    - `<d>`/`<t>` placeholders;
    - "first match wins";
    - "a validated reply";
    - drop "FA"/"FR", "roughly half", "smoke signal", "far", "rarely", "often";
    - fix stories 13, 17, 18, 19;
    - line 9 cites ADR-0012 for the guard;
    - "each scored 22/30";
    - pin exact Verdict values in the Run seam;
    - spelled-out numbers named in the shortcut;
    - `not checked:` fail-closed in Risks;
    - the miss step brings the spec, ADR-0019 and the glossary's Detail entry to `main`;
    - the holdout always runs, even after bad dev runs;
    - token arithmetic: about 2048 tokens left for input, and the eval uses the same context;
    - one cost and latency line;
    - bb tests named by path;
    - line 156 says "its provider's default reasoning".

---

# Round 3

Facts checked:
- **Audits:** audit 1 had 8 disagreements, 0 on rows the model labelled supported. Audit 2 had 8, 4 of them on rows the model labelled supported. The Watcher reviewed all 16 and kept the model's label (README Label check; commit `cf739cc`).
- **Input size:** across all 158 labelled rows, Evidence is at most 511 characters (95th percentile 244) and Claims at most 193.
- **Error strings:** `critic reply did not validate` and `<ExceptionName>: <message>` are in `agents.judge` today.

### [R3-1] [`structural`] Major: lazy continuation
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Proposed Edit:*** a blank line before lines 82, 135 and 182.

### [R3-2] [`design`, `style`] Major: other models can block or sink the gate
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Proposed Edit:*** the gate's holdout runs `--models qwen3.5:9b --record <scratch dir>` only. gemma4:12b and the hosted model run afterwards, for the README only, and can't affect the gate. The miss rule becomes: "a qwen3.5:9b holdout run that stops on a model error at the same row on 2 consecutive reruns is a miss".

### [R3-3] [`design`] Major: label noise against the 2/29 bar
*   ***AI Suggestion:*** ESCALATE
*   ***Justification:*** The class split is now known: 4 of the 16 disagreements were model-supported rows the Watcher first called not supported. The Watcher then reviewed them and judged the model right, so the audits give no count of wrong `supported` labels. Whether that review is enough to keep 2/29, or whether the false-reject bar should loosen (to 3/29, say), is the Watcher's call, and it has to be made now, before any run. The "human label wins" departure is valid and gets added either way.
*   ***Proposed Edit:*** add the class split and the "human label wins" departure to Risks; the bar per the Watcher's answer.

### [R3-4] [`design`] Major: context budget
*   ***AI Suggestion:*** CONTEST
*   ***Justification:*** Measured: Evidence ≤ 511 characters and Claim ≤ 193 across the labelled set; the summary check's Evidence is three Claims. Input is a few hundred tokens against roughly 2048 available. The client already warns at `input_tokens >= context`.
*   ***Proposed Edit:*** cite these sizes in the Context bullet, so it is checkable.

### [R3-5] [`design`] Major: the project as a Detail causes false rejects
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Proposed Edit:*** prompt rule: "The project the Claim is about is not a Detail on its own; the Evidence often doesn't name it." Story 4 covers a feature or version attached to something other than what the Evidence attaches it to. A Risks entry covers identity Details. The dev review reads false rejects as well as false accepts.

### [R3-6] [`design`] Major: the checkpoint reuses stale outcomes after a tokeniser fix
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Proposed Edit:*** `prompt_sha256()` also hashes the source of the `claims` module (`inspect.getsource`), so any change to the Verdict rule or tokeniser re-scores. Add a test.

### [R3-7] [`style`] Major: "every version or number" overclaims
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Proposed Edit:*** "every version or number written in digits" at lines 17, 29 and 151.

### [R3-8] [`style`] Major: the bar is described as relative
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Proposed Edit:*** "The bar is an absolute threshold for qwen3.5:9b, set from the baseline Critic's counts on the same labels. It reads the per-model counts, not the headline."

### [R3-9] [`style`] Major: unsourced numbers
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Proposed Edit:*** cite `evals/audit_result.json` and `evals/audit-1_result.json` (22/30), `evals/labelled.jsonl` (the composition), and "same results file" for 6/78, 4/29 and 35/78.

### [R3-N] Nits
*   ***AI Suggestion:*** PROPOSE FIX for all except:
    - section order: DECLINE, as in round 2.
    - wall-clock line: DECLINE. It is the operator's cost note.
*   ***Proposed Edit:***
    - `detail` gets `min_length=1` after stripping;
    - unit cases for `3.10+`, `50%`, `2x`, `3,4`;
    - "tokeniser bug" = behaviour that contradicts the clean-up rules as written;
    - the miss branch is merged to `main` by PR, and the spec status becomes `rejected (gate miss)`;
    - the pre-check deferral reason: "two changes in one gate, and format mismatches (`v2` vs `2.0`) risk false rejects";
    - Amendments become an H3;
    - "Implementation Decisions > Graph > Critic";
    - align the Alternatives wording with the ADR;
    - consistent bullet punctuation;
    - story 7 points to story 9;
    - "rejects 0 of the 29";
    - "on this labelled set";
    - de-duplicate the re-run and miss statements;
    - the Context bullet becomes a Prompt limit;
    - "(unchanged)" cites `agents.judge`;
    - story 22: "one store schema";
    - story 26: "limits overfitting to dev";
    - "No dev number is compared to the bar";
    - small precision fixes;
    - amendment wording, including "ADR-0019 supersedes ADR-0003's 'the critic rules' sentence";
    - line 153 gets "Accepted."

---

# Round 4

Facts checked:
- `guard._MD_SYMBOLS` removes `` ` ``, `*` and `_`.
- bb 10 and bb 13 script `{"verdict": …}` JSON (bb 01 uses its own model).
- Only `tests/test_replay.py::test_thin_recording_replays_offline` replays the thin fixture.
- Audit disagreements: audit 1 had 8, all model-not-supported/Watcher-supported; audit 2 had 4 + 4. All 16 were resolved to the model's label.

Resolution (auto accept, per the Watcher's instruction for rounds 4-5): every Major is PROPOSE FIX and applied.
- "bound on Critic calls";
- ordered clean-up steps for the Claim and each Detail (re-strip after step 2; `#` added);
- the hash includes `normalise`;
- label noise in both directions (12/30 and 4/30), two departures listed;
- "Narrow false-reject margin";
- bb 10 and 13 added;
- the project rule reworded (a Detail may name the project; the name alone doesn't make it not stated), plus a Risks line for digit-bearing names.

All Nits were applied except section placement and order (declined, as in earlier rounds).

---

# Round 5 (cap reached: accepted at cap)

Facts checked:
- `evals.judge_row` and `agents.judge` both build messages with `agents.critic_messages`.
- `normalise` uses the module-level `_QUOTES`, `_DASHES`, `_LINK`, `_MD_SYMBOLS` and `_LINE_START`, so the hash covers the whole `guard` module.
- watch-v1 runs qwen3.5:9b with reasoning off (ADR-0011).

Applied: every Major (fixed recordings dir per run and committed; clean tree and same-commit check before the holdout, `src/` frozen to the PR; third departure listed and README caveat required; reasoning-on alternative deferred with its trade-off; `test_replay.py` migrated and importers named; exact miss count), and these Nits: dash and `<>=~@` tokens with unit cases; no labelled-row text in the prompt; bar derivation; README-only runs non-blocking; dev/holdout file wording; watch-v1 Evals amendment; the audit rules listed as not amended; the joiner spelled out with a full template; style calibrations.

Declined:
- **quote the original piece in `not checked:`:** the cleaned token is what was matched, and the rare confusing forms (`3,4` → `34`) are pinned in unit tests.
- **timeout handled like a cut-off:** it would change the eval's error contract. Replies are a few hundred tokens, well inside the 120 s timeout.
- **section placement and link style:** as in earlier rounds.

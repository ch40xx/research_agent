# Stage 7: Critic Review, round 1

Target: `.scratch/critic-details/spec.md` (FeatureRange 1..End)
Context: ADR-0019, GLOSSARY.md, ADR-0003, ADR-0010, `.scratch/watch-v1/spec.md`
Reviewers (direct dispatch, all completed): egm-design (feature-spec-standard), egm-structural (feature-spec-standard), egm-style (persona rules)

| Reviewer | Blocker | Major | Nit |
|---|---|---|---|
| design | 0 | 8 | 6 |
| structural | 1 | 4 | 6 |
| style | 0 | 7 | 14 |

## design (egm-design)
- **design-1-1 (Major):** the Critic decides what gets checked, and nothing checks whether its Detail list is complete. A Critic that leaves out "to improve performance", or returns one trivial Detail, gets `supported`. The supported reason records no Details, so an omission can't be told apart from a wrong mark afterwards. Suggests a code check (each Detail is a substring of the Claim, or every number/version token in the Claim is inside some Detail), and at minimum listing the checked Details in the supported reason.
- **design-1-2 (Major):** the ship-bar thresholds have no stated basis, and the baseline false-reject rate is missing.
- **design-1-3 (Major):** one holdout run decides by a margin of one Claim (2/29 against 3/29). Sampling settings are not stated. The dev split has about 14 supported rows, so tuning false reject on it is mostly noise.
- **design-1-4 (Major):** the holdout may be contaminated, if the Detail categories in the prompt came from reading holdout misses.
- **design-1-5 (Major):** the order of build, fixtures and gate is undefined, and what a revert covers is unclear. The new Critic could be merged and used by cron before it passes. A known-failing replay test sits on the branch.
- **design-1-6 (Major):** the summary check will likely reject almost every summary, and nothing measures it.
- **design-1-7 (Major):** no Risks section, and Alternatives are only linked. ADR rationale gaps: "stricter prompt" was never tried, and gemma4:12b (already evaluated, local) is not discussed.
- **design-1-8 (Major):** stories 11 and 12 (error, unparseable and truncated replies) have no tests, and truncation detection relies on an implicit property.
- Nits: watch-v1 Interfaces changed without saying so (n1); glossary drift for Critic and Verdict (n2); story 26 and line 74 disagree (n3); reasons grow without limit and are ambiguous with `;` (n4); a zero-Details reply counts as a correct reject in the eval (n5); whether a resumed holdout run counts as one run, and whether the Verdict rule is frozen across dev runs (n6).

## structural (egm-structural)
- **structural-1-1 (Blocker):** the Alternatives Considered section is missing; ADR-0019's six options are not summarised.
- **structural-1-2 (Major):** the Risks & Mitigations section is missing. Uncovered risks: (a) the false-reject trade-off and fewer Highlights; (b) the Critic chooses the Details; (c) model text inside the "code-written" reason can break the footer bullet and the `; ` separator; (d) longer replies against the 120 s timeout and 4096 context.
- **structural-1-3 (Major):** a pinned Interface (watch-v1 lines 99 and 256) changes with no Interfaces section and no pointer to the amendment. The new reason strings are exact strings testers will assert on.
- **structural-1-4 (Major):** the ship-gate miss path disagrees with story 26 (README line), doesn't say what gets reverted or in what order, and says "results files" where the ADR says "the results file".
- Nits: references are not links (n5); the glossary contradicts the spec on the Critic (n6); section names differ from the standard, which is acceptable as house style (n7); duplicated facts with wording drift ("revision limit" vs "revise limit") (n8); "every case above" is ambiguous (n9); `# extra="forbid"` is a comment, not config (n10).

## style (egm-style)
- **style-1-1 (Major):** the miss path says three different things (lines 13, 42, 74), with three verbs (publish, keep, ships).
- **style-1-2 (Major):** "ship", "revert" and "green" have no defined scope.
- **style-1-3 (Major):** the ship bar has no source or rationale; the baseline false reject is not stated.
- **style-1-4 (Major):** the problem statement says "as if it were checked" (it was checked and wrongly passed) and misquotes ADR-0010; the issue is false accepts, not unchecked text.
- **style-1-5 (Major):** "Most of these are partly-supported Claims" has no count.
- **style-1-6 (Major):** the spec contradicts the glossary and watch-v1 Interfaces without saying so; "Critic" is used in two senses; the Verdict-rule function, its module and the type names are not pinned.
- **style-1-7 (Major):** story 14 ("a hostile Claim can't steer its own check") overclaims.
- 14 Nits: "about half" vs 55%; "keep their shape" is vague; one rule has three names; parse-failure terms are mixed; filler and figures of speech; persona and term inconsistencies with watch-v1; placeholder capitalisation; the checkpoint wording reverses cause and effect; terse fixture note; an unnamed ticket; a duplicated "Unchanged" list; an unlinked lesson; a hedge in line 104.

---

# Round 2

Reviewers (direct dispatch, all completed): design 0B/5M/6N, structural 0B/1M/8N, style 0B/3M/12N. None re-raises a settled finding (Issue 6 contested; Issue 18 and `;` escaping declined). Round not clean.

- **design-2-1 (Major):** the token check does no normalisation (backticks, `v1.8.2` vs `1.8.2`, `1,000`, `'s`, brackets), so formatting differences give false rejects, and the frozen rule can't be tuned in dev. Substring matching makes `3` covered by `0.3.1`.
- **design-2-2 / style-2-1 (Major):** line 126 is wrong. In the eval, a cut-off reply is a `PARSE_FAILURE` (wrong in both rates); a timeout stops the eval. With pinned sampling, a row that times out may never finish, and there's no rule for that.
- **design-2-3 (Major):** label noise (both audits 22/30) is not in Risks; the spec departs from watch-v1 line 164 (relabel when an audit fails) without saying so.
- **design-2-4 (Major):** before the gate, the committed eval fixture holds old replies; eval-seam tests have no source of new-shape replies.
- **design-2-5 (Major):** story 4 (wrong Release) can't be detected: the Release is in `release_tag`, not the text the Critic sees.
- **structural-2-1 (Major):** the glossary amendment uses the undefined term "Verdict rule" and contradicts the Label entry ("ground-truth Verdict … given by the labeller").
- **style-2-2 (Major):** the shortcut's upgrade trigger (dev or holdout misses show omitted reasons) can't be observed: per-row replies aren't kept.
- **style-2-3 (Major):** story 9 promises more than the digit-only coverage check does.
- Nits:
  - wording: "only place a reply becomes a Verdict" vs the error path; rule order (first match wins); "coverage check" named several ways; placeholder styles; the Alternatives lead-in is stale ("added in review"); FA/FR undefined; "roughly half", "good Claims", "smoke signal"; frequency words ("rarely", "often"); stories 13, 17, 18, 19 wording; line 9 cites ADR-0003/0004 for the guard (ADR-0012); audits "each" 22/30; pin exact values in Run seam cases; line 156 provider wording;
  - substance: spelled-out numbers aren't covered; `not checked:` in the revision turn may cut a correct number (fail-closed); the miss step doesn't say which branch docs reach `main`; no give-up rule after dev; token arithmetic; cost and latency;
  - structure: Goals heading; section order; Ship gate not a heading; bb test naming; line 11's forward reference; `shortcut:` inline in a spec.

---

# Round 3

Reviewers (all completed): design 0B/5M/5N, structural 0B/1M/6N, style 0B/4M/14N. None re-raises a settled finding. Round not clean.

- **structural-3-1 (Major):** lazy continuation at lines 82, 135 and 182 folds a normative paragraph into the previous nested bullet (step 5's "stay as they are" renders as a committed item).
- **design-3-1 / style-3-2 (Major):** the holdout runs 3 models, but the bar reads qwen only. A hosted cap error or a repeated failure can block or sink a qwen pass; "keeps failing" has no count; the cap rule (line 107) and the miss rule (line 122) overlap.
- **design-3-2 (Major):** label noise is not measured against the 2/29 bar; it should be split by class and the bar revised if 2 or more supported labels are expected to be wrong. Also an unstated departure from watch-v1's "human label wins".
- **design-3-3 (Major):** the context-budget claim is unsupported; an input over about 2048 tokens could overflow the context before `max_tokens`.
- **design-3-4 (Major):** "who changed what" plus "implied is not stated": release-note Evidence rarely names its project, so a correct Claim naming the project gets a not-stated Detail. That is a false reject.
- **design-3-5 (Major):** the checkpoint hash excludes the Verdict rule, so a tokeniser fix between dev runs reuses stale outcomes.
- **style-3-1 (Major):** "every version or number" claims more than the digit-only check does (lines 17, 29, 151).
- **style-3-3 (Major):** "compares two Critics on the same labels" misdescribes an absolute threshold.
- **style-3-4 (Major):** numbers without a source (22/30, the 46/16/16 split, 6/78, 4/29, 35/78).
- Nits:
  - design: an empty Detail passes; tokeniser forms (`3.10+`, `50%`, `2x`, `3,4`) and what counts as a tokeniser bug; the holdout has no `--record`; the miss branch is never merged and the spec status isn't updated; the pre-check deferral reason is weak.
  - structural: section order, amendments mixed into Interfaces, cross-reference paths, alternatives worded differently from the ADR, bullet punctuation.
  - style: story 7 vs case 4; wording on lines 9 and 13; duplicates; the context caveat's placement; the wall-clock line; "(unchanged)" error strings; story 22's MCP reason; story 26's reason; line 118; small precision fixes; amendment wording (Critic splits, the rule also reads the Claim, ADR-0003 line 3); line 153 has no mitigation.

---

# Round 4

Reviewers (all completed): design 0B/2M/6N, structural 0B/1M/9N, style 0B/5M/9N. None re-raises a settled finding. design-4-2 is partial churn: the round 3 rule "the project is not a Detail" clashes with the coverage check for project names that contain a digit. Round not clean.

- **style-4-1 (Major):** "budget's bound" misuses the defined term; watch-v1 keeps Critic calls outside the budget.
- **style-4-2 (Major):** the coverage check doesn't name its operand, and its clean-up steps have no order (`3.10's)`).
- **style-4-3 / design-4-n3 (Major):** the hash claim leaves out `guard.normalise`.
- **style-4-4 / design-4-1 (Major):** label noise is told in one direction only. The other 12 disagreements (model not supported, Watcher supported) bear on the false-accept bar. "Each" is ambiguous; the two departures aren't listed separately.
- **style-4-5 (Major):** "one-row tolerance" contradicts 2/29.
- **structural-4-1 (Major):** bb 10 and bb 13 script `{"verdict": …}` JSON and are missing from the migrated list.
- **design-4-2 (Major):** a project name with a digit vs the project rule gives `not checked: ag2` on correct Claims.
- Nits:
  - wording and cross-references: digit words copied exactly; Detail's inline definition; guard description; "outcomes" vs "replies"; story 26; ADR-0003 amendment form; Verdict amendment error wording; project statement duplicated; cap sentence placement; minor wording; ADR-0019 wording;
  - test inventory: name `test_replay`'s thin test; `1.2.x` and `#1234` edge cases;
  - gate and miss path: holdout hash must equal the last dev run's; the miss branch must stay reachable; a partial-miss record; "before any run of the Detail Critic"; any resume is the same run; other models' files on a miss; the pass step doesn't mirror the miss step;
  - structure: link style; reason format split; section placement.

---

# Round 5 (cap)

Reviewers (all completed): design 0B/4M/6N, structural 0B/1M/4N, style 0B/1M/13N. None re-raises a settled finding. Round not clean; the cap of 5 rounds is reached. The loop ends as "accepted at cap" per the Watcher's instruction (apply round 5, then Stage 8).

- **design-5-1 (Major):** gate recordings go to an uncommitted scratch dir, so the analysis gap repeats.
- **design-5-2 (Major):** the freeze is wider than the hash checks (message builder, `normalise`'s constants, model settings, clean tree, `src/` after the holdout); a mismatch has no defined outcome.
- **design-5-3 (Major):** publishing gate numbers is a third, unlisted departure from watch-v1's audit rule.
- **design-5-4 (Major):** Alternatives omit "reasoning on for the Critic".
- **structural-5-1 (Major):** `tests/test_replay.py` scripts the Critic via `test_graph.ruling` and must migrate; 5 importer files are unnamed.
- **style-5-1 (Major):** the miss rule's count is ambiguous ("2 consecutive reruns").
- Nits:
  - coverage check: dash-glued digits and `>=`/`@` tokens; `not checked:` shows the cleaned token;
  - gate and docs: holdout rows seen by the Watcher in audits; bar derivation; README-only runs blocking; "(all three models)" wording; the watch-v1 Evals hash amendment; timeout vs cut-off asymmetry; the joiner code span renders without its spaces; link and label consistency; several style calibrations.

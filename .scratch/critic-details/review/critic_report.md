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

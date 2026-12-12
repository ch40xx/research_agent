# One written labelling rubric: a contradicted Detail makes a Claim unsupported, a missing one makes it partly supported

Both earlier label audits failed at 22 of 30 because the Watcher and the labeller read the one-sentence rule differently. `evals/LABELLING.md` is now the only rule both apply. It splits a Claim into Details (names and versions, named features, what changed, reasons, scope words) and marks each stated, missing or contradicted. A Detail is stated only if the Evidence says it or directly paraphrases it. Any contradicted Detail makes the label `unsupported`; otherwise all stated is `supported`, some stated is `partly_supported`, and none is `unsupported`. Numbers are judged on value, not format. Worked examples come from every audit and calibration disagreement.

The first draft had a "core Detail" rule instead: a wrong or missing core change made the Claim unsupported. Calibration on 20 dev rows showed "core" is undefined when a Claim reports several changes: the Watcher marked every contradicted change unsupported, and the labeller marked them partly. The rule was rewritten before any holdout row was audited, and every row with no human label was relabelled.

## Considered Options
- Keep the one-sentence rule and only retrain the Watcher: rejected. Two audits failed on it, so the gap is in the rule, not in effort.
- The core-Detail rule: rejected after calibration, as above.
- Weight Details (e.g. a version counts less than a feature): rejected. Weights need their own calibration and are harder to apply blind than a three-way mark.

## Consequences
- The release's own version is almost never in the changelog Evidence, so a Claim that names it can't be `supported`. The current Researcher names one in most Claims, so fresh weeks yield few supported rows: the fresh set needed 9 backfilled weeks to reach 30 per class.
- Rows 2, 10, 22, 23 and 24 of the worked examples disagree with labels the Watcher kept earlier. The human label wins on those rows; the rubric governs new labels.
- The rubric is frozen for the number pre-check milestone.

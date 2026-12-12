# A read holdout becomes dev; every fresh labelled row is holdout

The holdout was read for design after the Critic Details gate missed (ADR-0019), so it can no longer test a prompt change honestly. Its 107 rows are rewritten to `split: dev` in a one-time data edit. Every row from the fresh labelled set gets `split: holdout`, and none goes to dev. This amends ADR-0005's split of one third dev and two thirds holdout for new rows: dev has 158 rows after this rewrite, so every new label is spent where it is scarce.

The fresh rows are real Researcher drafts only, with no perturbed copies. Real drafts are already mostly not supported (65 of 108 in the first set), and the "wrong version" perturbation is exactly what the next gate's number pre-check catches, so perturbed rows would inflate its false-accept score. Discovery Claims are left out too: backfilled weeks run Discovery on today's web, so they would repeat Claims already in dev.

A row counts as read once anyone designing the Critic has seen a Critic Verdict on it, or its model label next to a human one. Labelling it blind does not make it read, so the third label audit samples from the fresh holdout only and certifies the labels the next gate is scored on.

## Considered Options
- Perturbed copies as in ADR-0005: rejected. They are synthetic, and the wrong-version kind is what the gated change catches for free.
- Keep the one-third dev split for new rows: rejected. A third of the new labelling would go to a pool that is already large.
- A new split name (e.g. `holdout2`), with the old holdout left as it is: rejected. It needs a CLI and eval change, and every later gate has to name the right split. Git history already keeps the old file, so earlier holdout numbers can be reproduced at their commit.
- Include Discovery rows, deduplicated by claim text: rejected. Reworded near-duplicates would still leak between dev and holdout.
- Drop the read rows: rejected. That shrinks dev to 51 rows for no gain.

## Consequences
- `labels split` still gives new rows a third to dev, so fresh rows must be set to holdout some other way (decided in the fresh labelled set spec).
- If an audit fails, its disagreements are opened to fix the rubric (ADR-0005), and only those rows move to dev. Agreed rows were labelled blind and only counted, so they stay in holdout with their human labels.
- Results files recorded before the rewrite refer to the old 107-row holdout. Their commit field identifies which file they used.

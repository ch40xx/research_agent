# Two failed label audits: no headline number, disagreements resolved by review

Amended 2026-12-12 (ADR-0020): a third audit is drawn from the fresh holdout. It failed 26/30; the one allowed re-audit passed 29/30.

ADR-0005 publishes a headline only if the Watcher's blind 30-row audit agrees with the model labels on at least 27 rows. Both audits came out at 22 of 30. Every disagreement was reviewed afterwards: the Watcher's misses under the agreed rules (a version, reason or scope word the Evidence doesn't state makes a Claim partly supported; ADR-0015), including deliberately broken Claims passed as supported. The Watcher kept the model's label for each. The results file stays at `headline: null` and the README shows the rates with this caveat.

A repeat audit samples only rows with no human label, so the Watcher never re-audits rows already seen next to the model's labels.

## Considered Options
- Re-audit the same 30 rows: rejected. After seeing the model's labels a pass is guaranteed and proves nothing.
- Let Claude fill the human labels, or set them to the model's: rejected. The audit exists to check the model against a human; a model "human" label is a false record.
- Publish the headline anyway on the grounds that the misses were the Watcher's: rejected. That judgement was made after seeing the answers, not blind.

## Consequences
- Rates are reported per model with counts, but not as a validated headline.
- No third audit is possible on this set: only 13 unaudited rows the model labelled supported remain, and an audit needs 15. A larger set is needed to try again.

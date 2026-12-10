# 16: A repeat audit draws fresh rows

**Why:** the first audit (2026-12-10) failed, 22 of 30. All 8 disagreements were the Watcher's misses under the agreed rules (a claim adding a release version or a reason is `partly_supported`); the Watcher reviewed them and accepted the model labels. A fair second audit must be blind, so it can't reuse the 30 rows the Watcher has now seen next to the model's labels. `labels audit` samples with seed 0 from every row, so today it would pick the same 30.

Spec: Interfaces > Labelled set, step 4 (sentence added 2026-12-10).

**Blocked by:** none.

**Status:** ready-for-agent

- [ ] `labels audit` samples only from rows whose `human_label` is null. The class rule (15 the model labelled supported, 15 not) and the refusal when a class is short apply to that pool.
- [ ] Sampling stays deterministic (seed 0) over the remaining pool.
- [ ] `labels agree` is unchanged: it scores only the rows in the audit file it is given.
- [ ] Tests (no network): a set where some rows already have `human_label` never puts those rows in the audit; a short class after exclusion refuses with the existing message.
- [ ] `evals/README.md` step 5 and 7: one line saying a failed audit is followed by a fresh one, not a relabel of the same rows.

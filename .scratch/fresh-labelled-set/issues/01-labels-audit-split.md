# 01: `labels audit --split` samples one split only

**What to build:** The Watcher can draw the 30-row blind audit from one split of the labelled set, so that the third audit certifies only the holdout rows the next gate is scored on. Without the flag, `labels audit` behaves exactly as today. Spec: Implementation Decisions > Code; Testing Decisions; stories 21-23. ADR-0020.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] `research-agent labels audit FILE --out OUT [--split {dev,holdout}]`. The choices match `eval critic --split`, and argument parsing rejects any other value.
- [ ] `audit_sample` takes an optional split. When a split is given, the pool is only rows in that split (rows with no split are left out). The existing rules still apply on top:
  - rows with a human label or no model label are out;
  - 15 rows labelled supported and 15 labelled not supported, with partly supported counted as not supported;
  - fixed seed.
- [ ] Without a split, the pool, the sample and the refusal message are byte-identical to today's. The existing `audit_sample` tests pass unchanged.
- [ ] A short class refuses as today. With a split, the message reads `audit needs 15 rows the model labelled {name}; the {split} split has {n}`. Without a split it stays `...; the set has {n}`.
- [ ] Unit tests next to the existing `audit_sample` tests cover the split filter on in-memory rows:
  - holdout only;
  - rows with no split are excluded;
  - the short-class message in a split.
- [ ] The README's "Labelled set" line for `labels audit` shows `[--split dev|holdout]`.
- [ ] `labels agree`, `labels split`, `export`, the row format and the eval code are unchanged.

## Contract
- CLI: `uv run research-agent labels audit FILE --out OUT [--split {dev,holdout}]`; FILE is labelled-set JSONL, OUT the audit JSONL; exit 0 on success, nonzero with the refusal message on stderr.
- Function: `research_agent.labels.audit_sample(rows, split=None)`.

## Black-box cases (CLI seam, for the tester)
- With `--split holdout` on a file where dev alone could fill the audit, every sampled id is a holdout row, 15 per class.
- Without `--split`, the audit file is identical to the current behaviour on the same file.
- With `--split holdout` and a holdout short in one class while dev has plenty, the exit is nonzero, and the message names the class and `holdout split`.
- Prior art: `tests/blackbox/12/test_12.py` (audit block).

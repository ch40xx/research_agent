## 01 labels-audit-split
- decision: split filter lives inside `audit_sample(rows, split=None)` | why: pure, unit-testable on in-memory rows; no-split path untouched | rejected: pre-filtering rows in cli.py
- interview q: why must the third audit certify only the holdout rows the next gate is scored on, rather than the whole set?

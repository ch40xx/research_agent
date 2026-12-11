## 01 verdict-rule
- decision: MarkedDetail.detail is Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)] | why: blank/whitespace-only fails and the constraint shows in the strict JSON schema | rejected: field_validator (more code, invisible in schema)
- decision: coverage tokens pooled across all Details; comma drop via (?<=\d),(?=\d) | why: "1,2,3" collapses fully, prose commas survive | rejected: replace(",", "")
- interview q: why does code, not the Critic, decide "supported"? (model only marks stated/not; the rule adds a deterministic check that every digit token in the Claim was looked at)

## 02 run-critic-details
- decision: fakes.marked(verdict, reason, messages) puts the Claim text into a supported Detail | why: the coverage check turns any Claim with a digit into partly_supported unless a Detail repeats it | rejected: stripping digits from every test Claim
- decision: judge keeps returning (Verdict, UsageRecord | None) | why: callers unchanged | rejected: changing the signature
- decision: migrated unsupported/partly replies as not-stated Details, so reasons read `not stated in Evidence: <d>` | why: pins the Verdict rule's real output | rejected: keeping old free-text reasons
- decision: test_evals.py gets a local ruling() returning Verdict (user, 2026-12-11) | why: evals.judge_row stays on Verdict until 03 | rejected: pulling the evals migration into 02
- gotcha: slice 01's bb file shared a basename with tests/test_verdict_rule.py and broke pytest collection; renamed to test_critic_details_01.py
- interview q: why does the Verdict rule live in code, not the prompt? which failures does the coverage check close that the model can't?

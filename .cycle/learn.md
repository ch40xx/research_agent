## 01 verdict-rule
- decision: MarkedDetail.detail is Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)] | why: blank/whitespace-only fails and the constraint shows in the strict JSON schema | rejected: field_validator (more code, invisible in schema)
- decision: coverage tokens pooled across all Details; comma drop via (?<=\d),(?=\d) | why: "1,2,3" collapses fully, prose commas survive | rejected: replace(",", "")
- interview q: why does code, not the Critic, decide "supported"? (model only marks stated/not; the rule adds a deterministic check that every digit token in the Claim was looked at)

# 01: The Verdict rule and the Critic reply schema

**What to build:** the pure rule that turns a Critic's marked Details and the Claim's text into a Verdict. It covers the coverage check, the four ordered cases and the code-built reason. Nothing calls it yet: this is the expand step, so every existing test stays green.

Spec: Interfaces > Contracts (Critic reply, The Verdict rule); Testing Decisions > Unit.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] `MarkedDetail` and `CriticReply` exist as in the spec's type shape. Both forbid extra fields, and a `detail` that is empty or only whitespace fails validation.
- [ ] `verdict_from(details, claim) -> Verdict` is pure and applies the cases in order; the first match wins:
  - zero Details → `unsupported`, reason `critic returned no Details`;
  - all stated and no uncovered token → `supported`, reason `every Detail stated in Evidence: <d>; <d>`;
  - none stated → `unsupported`;
  - otherwise → `partly_supported`, including the case where all are stated but a token is uncovered.
- [ ] Coverage check, run on the Claim and on each Detail:
  - apply `guard.normalise`, then drop any `,` between two digits;
  - a token is a match of `\d+(?:\.\d+)*`;
  - match whole tokens only, never substrings;
  - list uncovered tokens in Claim order, without repeats.
- [ ] Reason format:
  - Detail whitespace is collapsed and Details are listed in reply order;
  - for cases 3 and 4, the parts `not stated in Evidence: …` and `not checked: …` are joined by ` | `, and a part that doesn't apply is omitted.
- [ ] Unit tests (no network) cover:
  - each case, including that the order decides;
  - every coverage example in the spec, plus `1,000` against `1000`, `3,4` → `34`, a backticked version, `pydantic>=2.0`, and `3` not covered by `0.3.1`;
  - Detail order, the joiner and whitespace collapsing.
- [ ] Do not change `judge()`, `evals`, the prompt or any existing test.

## Contract
- `research_agent.claims.MarkedDetail(detail: str, stated: bool)`, `research_agent.claims.CriticReply(details: list[MarkedDetail])`, both `ConfigDict(extra="forbid")`.
- `research_agent.claims.verdict_from(details: list[MarkedDetail], claim: str) -> Verdict` (the existing `Verdict` model: `verdict`, `reason`).
- Uses `research_agent.guard.normalise`; does not change it.

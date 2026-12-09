# Version numbers come from the Release tag shown by code, not from Claim text

The Report groups each Seed's Claims under their Release tag, which code takes from the GitHub Releases API. The Researcher is told not to state version numbers in Claims. If a Claim still states a version that its Evidence doesn't contain, the Critic rules it not supported, and it goes through the normal revise loop.

Wrong version numbers are the first failure the problem statement names. A Release's version usually appears in its tag, not in the passage a Claim cites, so a Critic that sees only the Claim and its Evidence (ADR-0003) can't confirm it. Letting code copy a fact it already holds is the same rule as Highlights (ADR-0010): the LLM never retypes what code knows.

## Considered Options
- Code adds a header (Source URL, Release tag, title, date) to the Critic's input: rejected. It widens what the Critic sees, which changes ADR-0003, ADR-0009 and the labeller's input in ADR-0005.
- Code finds version-like strings in a Claim and checks them against the tag: rejected. It needs a parser for formats such as `v0.3.1`, `0.3.1` and `pkg==0.3.1`, plus rules for Claims sourced from PRs or docs.

## Consequences
- Wrong-version perturbations in the eval set (ADR-0005) become easy negatives, because Seed Claims no longer state versions. Watch whether they inflate the Critic's apparent accuracy.
- Not yet tested against real model output. The first thin run checks whether the Researcher follows the no-version rule.

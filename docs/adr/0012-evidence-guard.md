# Code checks that Evidence really appears in the Source before the Critic sees it

Before a Claim reaches the Critic, deterministic code checks its Evidence against the exact text the Researcher was shown for that Source URL. That text is the fetched page, or, for a Release, the notes of the Release the Claim names. A Release-sourced Claim's Source URL is the Release's GitHub page, and that page counts as shown. Matching normalises whitespace, quote and dash characters, and markdown symbols. A Claim fails the check if its Source URL wasn't fetched or shown in this run, or if its Evidence isn't found. A failed Claim is recorded as "unsupported" with the reason "evidence not found in source". It goes back to the Researcher like any other rejection, within the same limit of 2 revisions.

The Critic sees only the Claim and its Evidence (ADR-0003), so it can't tell invented Evidence from real Evidence. This check covers that gap without an LLM call. When the Evidence comes from Release notes, matching it against the named Release's notes also catches a Claim tagged with the wrong Release. For a Claim sourced from a linked page, the tag is not checked, so its coverage credit rests on the Researcher's tag.

## Considered Options
- No check; the Critic alone: rejected. A fluent passage the model invented would pass.
- Drop the Claim at once on a failed check: rejected. A 9B model often changes backticks or quote marks when copying, and that would cost true Claims.
- The Researcher cites numbered passages and code copies the text: deferred. It changes the Researcher's tool contract before anyone knows how often the simple check fails.
- Fuzzy matching (snap Evidence to the closest passage, e.g. with `difflib`): deferred. It's the next step if the first thin run shows many rejections of honest Evidence.

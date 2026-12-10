# A Release's GitHub title counts as its tag in the guard

The first live recording dropped every Claim about langgraph 1.2.25: the Researcher read the release page, whose title is `langgraph==1.2.25`, and used that as the tag; the tag is `1.2.25`. The guard now accepts a Claim whose `release_tag` equals a Release's tag or, failing that, the non-empty title of exactly one Release in the window, and stores the Claim under the real tag. One helper does the match for both the guard and the stored tag, so they can't drift.

## Considered Options
- Tell the Researcher in the prompt to use the tag, not the title: rejected. A 9B model can still copy the title; code can't miss.
- Pick the first Release when two share a title: rejected. A guess files the Claim under the wrong Release and credits the wrong coverage, silently.

## Consequences
- Invented or shortened tags (`v1.8.2` for `v0.25.0`, `v1.7.12` for `langchain-anthropic==1.7.12`) still fail, correctly. The revision message doesn't list the valid tags, so the Researcher usually withdraws instead of correcting. Candidate follow-up.

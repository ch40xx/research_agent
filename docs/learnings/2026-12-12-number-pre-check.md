# Number pre-check: what was new and what broke

## New
- A deterministic check inside the agent loop, gated like a model change: a ship bar written before the holdout run, one run, a pre-planned negative-result path.
- A pure rule shared by the pipeline and the eval (`guard.missing_numbers`), so the eval can't score a different rule than the one that runs.
- Rows the rule rejects never enter the eval's checkpointed loop, so the checkpoint stamp stays valid and no Critic call is spent on them.
- A report-only live rerun into a copy of the store, to measure what the holdout eval can't see (the revision loop).

## Numbers
- Dev (162 rows, tuning only): the rule flags 76/117 not-supported rows and 1/45 supported.
- Holdout gate (`evals/results/critic-holdout-20261212T123618Z.json`): qwen3.5:9b FA 129 → 26/147, FR 0 → 0/43; gemma4:12b FA 22/147; hosted FA 12/147, FR 1/43. Pre-check rejected 113/190 rows, 0 of them labelled supported.
- Live week 2026-12-09 (`evals/results/live-week-agent-frameworks-2026-12-09.json`): supported Seed Claims 19 → 7, 11 withdrawn, 15 number rejections, Uncovered Releases 9 → 14, no Highlights.

## What broke
- The Researcher can't fix a number rejection: told `numbers not in evidence: 1.2.25`, it writes "The langgraph 1.2.25 release ..." again, or withdraws. The thin fixture re-record dropped every Seed Claim the same way. The check works; the Researcher's revision doesn't.
- 27 existing tests failed: their fakes paired Claims with digits and Evidence without. Only fake data changed; one black-box test (bb 03 revision cap) silently moved from Critic rejections to guard rejections and needed digit-free texts to keep testing what it meant to.
- The first draft of the boundary rule (lookbehind on `.`) would have missed `alpha.3`; caught by checking it against the recorded fixture before the spec, then replaced by the tokenizer from the reverted Critic Details code.
- The live rerun had no Highlights: the selection call returned an invalid pick. Pre-existing, but the shorter Claim list makes the Report look emptier.

## Follow-up: own Release version allowance (rejected)
- Asked why live Claims kept failing: all 15 live number rejections were the Claim's own Release version, true and already verified by the guard. The Researcher isn't inventing numbers; changelog lines just don't repeat the version.
- Built the allowance (ticket 03: matched tag/title numbers count as stated, only when the Evidence came from that Release's notes), amended the rubric, relabelled 107 holdout rows blind (85 subagents, 22 the Watcher). 50 + 17 rows moved partly → supported.
- Gate 2 missed: qwen FA 62/80 (77.5%, bar 43.5%), FR 4/110. The number check had been a proxy: Claims with the version often also carry an unstated reason or scope word, and with the version allowed they reach a Critic that passes them.
- The hosted Critic's FR rose to 67/110 because the Critic never sees the tag. Any future allowance must also show the Critic the tag.
- Labellers split on whether the package name in the tag counts; settled with the Watcher before the human relabel (whole tag counts). A rubric line written for one case (version) gets read for its neighbour (name) at once.
- Reverted per the pre-registered miss path; code, rubric and labels kept at tag `own-release-version-miss`.

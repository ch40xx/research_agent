# The guard rejects a Claim whose numbers the Evidence doesn't state

**Status: accepted (2026-12-12).** The single holdout run (`evals/results/critic-holdout-20261212T123618Z.json`) of qwen3.5:9b with the pre-check in front of the Critic gave false accept 26/147 and false reject 0/43, against a bar set in advance of ≤ 64/147 and ≤ 3/43 (baseline 129/147 and 0/43, `evals/results/critic-holdout-20261212T100139Z.json`). The pre-check rejected 113 of the 190 holdout rows, none labelled supported. One live rerun of the 2026-12-09 week (`evals/results/live-week-agent-frameworks-2026-12-09.json`) cut supported Seed Claims from 19 to 7: the Researcher keeps the version in its revisions.

Most of the local Critic's false accepts are Claims that add a version the Evidence never states. The rubric (ADR-0021) never calls such a Claim supported, and a prompt can't stop a 9B model from letting it through (ADR-0019). So the check moves to code. The guard pulls every number written in digits out of the Claim and requires each one to appear in the Evidence as a whole number (`1.8` does not match inside `1.8.3`). A Claim that fails goes back to the Researcher with the missing numbers named, the same way "evidence not found" does, and costs no Critic call. In the eval, a row that fails the pre-check counts as not supported; every other row gets the Critic's Verdict.

## Considered Options
- Downgrade a supported Verdict after the Critic: rejected. Same scores, but every Claim pays for a Critic call, and the revision reason comes from code anyway.
- List the missing numbers in the Critic prompt: rejected. The LLM still decides, so the guarantee is gone, and ADR-0019 showed the model ignores this kind of line.
- Check dotted versions only: rejected. On dev it catches 73 instead of 76 of 117 not-supported rows, with the same 1 of 45 supported rows flagged, and it misses bounds like `<10`.

## Consequences
- The check can't see added reasons or scope words; those stay the Critic's job.
- A number the Evidence writes in words ("three") fails the check. Revision fixes that by writing the Claim's number as the Evidence does.
- The Researcher names an unstated version in most first Drafts (55 of 81 in the fresh set), so live runs will revise more and may drop or withdraw Claims. The holdout eval can't see that loop. After a gate pass, one live backfilled week is run and its rejections, revisions and dropped Claims are reported against the same week's earlier run, with no bar.
- On a miss, the code is reverted on the branch and kept at tag `number-pre-check-miss`. This ADR is then marked rejected with the numbers.

# A Claim's own Release version counts as stated when its Evidence is from that Release's notes

**Status: proposed (2026-12-12).** Amends ADR-0021 (rubric) and ADR-0022 (number pre-check). Ships only if one holdout run of qwen3.5:9b on the relabelled holdout gives a false-accept rate ≤ 43.5% (the 64/147 bar of ADR-0022 as a rate) and a false-reject rate ≤ 7.0% (3/43 as a rate). On a miss, only this change is reverted; ADR-0022's check stays.

The number pre-check shipped, and the live rerun of 2026-12-09 cut supported Seed Claims from 19 to 7. All 15 of its number rejections were the Claim naming its own Release's version ("Release 1.3.0 drops Python 3.10", filed under `langgraph==1.3.0`). Changelog lines don't repeat the version: the Release heading carries it. The guard already proves that version: the tag must match a Release fetched from GitHub for this window, and the Evidence must be found in that Release's notes. So a number that is in the matched Release's tag or title (and, for labels, the package name in it), on a Claim whose Evidence came from that Release's notes, counts as stated. An invented tag is still rejected before this point (tag not in window), a version of another Release still fails, and every other number still has to be in the Evidence. Discovery Claims have no Release and get no allowance.

The rubric changes with it, so the eval keeps measuring what the pipeline does: labelled rows carry their Release tag and whether the Evidence is from its notes, and every holdout row whose only unstated number was that version is relabelled blind (model rows by fresh labelling subagents, the Watcher's own rows by the Watcher).

## Considered Options
- Guard only, eval unchanged: rejected. The eval would stop measuring what the pipeline does.
- Tell the Researcher in the revision turn to drop the version: rejected as the fix. It keeps rejecting true statements, and ADR-0019 showed the local model ignores such lines.
- Allow any tag in the window: rejected. A Claim could borrow a neighbouring Release's version.

## Consequences
- 107 holdout rows (85 model-labelled, 22 the Watcher's) and 46 dev rows are affected. Dev rows are not relabelled in this change: dev labels on those rows follow the old rubric until the next labelling pass.
- The audit that set the headline was under the old rubric; the relabelled Watcher rows are the Watcher's own, so human labels stay human.

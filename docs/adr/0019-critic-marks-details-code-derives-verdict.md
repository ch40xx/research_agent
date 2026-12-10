# The Critic marks each Detail; code derives the Verdict

The Critic no longer gives a Verdict directly. In one call, it splits the Claim into its Details and marks each one as stated or not stated in the Evidence. Code derives the Verdict from the marks. If every Detail is stated, the Verdict is supported. If some are, it is partly supported. If none are, or the Critic returns no Details, it is unsupported. Code also checks the split: a version or number written in digits in the Claim that no Detail repeats as a whole token keeps the Claim from being supported (the spec pins the tokens). Code writes the reason. A rejection lists the Details not stated and any version or number left unchecked, so a revision is told what to cut. A supported reason lists the Details checked, so a split that was too coarse is visible later. The three Verdict values, the store, the Report and the evals stay as they are.

The local Critic (qwen3.5:9b) passed 43 of the 78 holdout Claims labelled not supported, mostly partly-supported ones: the Claim adds a version, a reason or a scope word that the Evidence doesn't state. Asked for one overall Verdict, a 9B model lets such an addition through. Marking one narrow Detail at a time is a smaller judgment, and the rule that one unstated Detail sinks the Claim then lives in code rather than in the prompt. The change ships only if a single holdout run of qwen3.5:9b gives a false-accept rate of at most 23/78 and a false-reject rate of at most 2/29. Tuning happens on the dev split only, with at most 3 dev runs: the first prompt plus 2 revisions. The gate runs on the unmerged branch, before any fixture is re-recorded. If the holdout misses the bar, the code is not merged. This ADR is marked rejected with the numbers, and the results files and a README line are committed.

## Considered Options
- Make a hosted model the run's Critic: rejected. Its false-accept rate is 6/78, but its false-reject rate is 4/29, 6 of its replies failed to parse, it has a free-tier daily cap, and it would break the local-first default (ADR-0011).
- A code pre-check that every number or version in the Claim appears in the Evidence: deferred. It is cheap, but it can't catch added reasons or scope words. It could be added later as an extra guard.
- A stricter prompt only: rejected. It is the smallest change, but the least likely to move a 9B model.
- Split and mark in two Critic calls: rejected. It doubles the Critic calls and changes the spec's bound on them.
- The Researcher submits the Details: rejected. The author of a Claim would then choose what gets checked.
- The Critic writes its own reason: rejected. Free text can drift from the marks.
- Each Detail must be a verbatim span of the Claim: rejected. Reasons and scope words are rarely contiguous, so false rejects would rise.
- gemma4:12b as the local Critic on its own: not chosen. Its holdout false-accept rate is 35/78, still far above the bar. The Detail prompt can be tried on it later.

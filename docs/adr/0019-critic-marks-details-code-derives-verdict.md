# The Critic marks each Detail; code derives the Verdict

The Critic no longer gives a Verdict directly. In one call, it splits the Claim into its Details and marks each one as stated or not stated in the Evidence. Code derives the Verdict from the marks. If every Detail is stated, the Verdict is supported. If some are, it is partly supported. If none are, or the Critic returns no Details, it is unsupported. Code also writes the reason, `not stated in Evidence: <Detail>; <Detail>`, so a revision is told exactly what to cut. The three Verdict values, the store, the Report and the evals stay as they are.

The local Critic (qwen3.5:9b) passed 43 of the 78 holdout Claims labelled not supported, mostly partly-supported ones: the Claim adds a version, a reason or a scope word that the Evidence doesn't state. Asked for one overall Verdict, a 9B model lets such an addition through. Marking one narrow Detail at a time is a smaller judgment, and the rule that one unstated Detail sinks the Claim then lives in code rather than in the prompt. The change ships only if a single holdout run of qwen3.5:9b gives a false-accept rate of at most 23/78 and a false-reject rate of at most 2/29. Tuning happens on the dev split only, with at most 3 dev runs: the first prompt plus 2 revisions. If the holdout misses the bar, the old Critic stays, this ADR is marked rejected with the numbers, and the results file still ships.

## Considered Options
- Make a hosted model the run's Critic: rejected. Its false-accept rate is 6/78, but its false-reject rate is 4/29, 6 of its replies failed to parse, it has a free-tier daily cap, and it would break the local-first default (ADR-0011).
- A code pre-check that every number or version in the Claim appears in the Evidence: deferred. It is cheap, but it can't catch added reasons or scope words. It could be added later as an extra guard.
- A stricter prompt only: rejected. It is the smallest change, but the least likely to move a 9B model.
- Split and mark in two Critic calls: rejected. It doubles the Critic calls and changes the spec's bound on them.
- The Researcher submits the Details: rejected. The author of a Claim would then choose what gets checked.
- The Critic writes its own reason: rejected. Free text can drift from the marks.

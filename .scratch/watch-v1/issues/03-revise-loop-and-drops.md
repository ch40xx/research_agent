# 03: Revise loop and dropped Claims in the footer

**What to build:** A Claim that isn't supported goes back to the Researcher that wrote it, with the reason, and can be revised. This covers a guard rejection, an "unsupported" Verdict and a "partly supported" Verdict. A Claim still not supported after 2 revisions is dropped. The footer lists every dropped or withdrawn Claim with its last reason and who rejected it. Spec: Graph > Revise loop and Critic, Report; Interfaces > Model replies, Claims checks and drafts. Stories 19–21.

**Blocked by:** 02b.

**Status:** ready-for-agent

- [ ] Each round adds one turn to the branch Researcher's own conversation. The turn lists the rejected Claims by ID, with their reasons.
- [ ] The Researcher replies with `submit_claims`:
  - a revision keeps its ID, with `version + 1`;
  - an ID it leaves out is withdrawn (status `withdrawn`).
- [ ] At most 2 rounds, so at most 3 checks per Claim. A Claim still not supported after that is dropped, with its last reason.
- [ ] "Partly supported" counts as not supported. Only "supported" Claims are published.
- [ ] The footer's "Dropped" section lists each dropped or withdrawn Claim as `<text>: <last reason> (<guard|critic|withdrawn>)`, using its last text.
- [ ] Seam 1 tests:
  - a Claim rejected three times is dropped and listed with its reason and who rejected it;
  - a Claim rejected once and then fixed is kept, as version 2;
  - a guard rejection goes back for revision instead of being dropped at once;
  - an ID left out is withdrawn.

## Contract
- Same CLI and `run_watch` as 02a.
- `RunResult.claims` exposes `status`, `version`, `last_reason` and `rejected_by`.
- The footer's Dropped line format is as above.

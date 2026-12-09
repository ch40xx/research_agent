# 08: Highlights and checked summary

**What to build:** The Report leads with Highlights:
- three supported Claims, chosen by the model and copied word for word by code;
- a summary of at most two sentences, written only from those three Claims and checked by the Critic.

A quiet week with fewer than three supported Claims has no Highlights. A summary that fails its check is left out. Spec: Graph (merge and LLM call sites), Report; Interfaces > Model replies, Report layout. Stories 22–24. ADR-0010.

**Blocked by:** 03, 05.

**Status:** ready-for-agent

- [ ] After the merge, with at least three supported Claims, one selection call is made (Researcher model, branch `merge`). It returns `{ids}`, and code copies those Claims' text from the run, in the order returned.
- [ ] Unless the selection returns exactly three distinct IDs of supported Claims, there are no Highlights.
- [ ] With fewer than three supported Claims, there are no Highlights and no selection call.
- [ ] The summary:
  - is written with the Researcher's model, from the three Claims only;
  - is left out if it has more than two sentences. Code counts a sentence as ending at `.`, `!` or `?` followed by whitespace or the end of the text.
  - is checked by the Critic, with the three Claims as its Evidence. The guard doesn't apply.
  - is left out if it fails that check.
- [ ] A selection or summary call that errors leaves that part out.
- [ ] Seam 1 tests:
  - three picked IDs render their text, in the order picked;
  - invalid or duplicate IDs mean no Highlights;
  - a three-sentence summary is left out;
  - a summary that fails the Critic is left out;
  - a selection error means no Highlights;
  - fewer than three supported Claims means no Highlights and no selection call.

## Contract
- Same CLI and `run_watch` as 02a.
- The Report starts with a "Highlights" section, as in Interfaces > Report layout.
  - The section is absent when fewer than three Claims are supported, or when the returned IDs are invalid or duplicated.
  - The summary is absent when it has more than two sentences, fails the Critic, or its call errors.

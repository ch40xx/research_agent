# Stage 6: Comprehension Test

Target: `.scratch/critic-details/spec.md` (FeatureRange 1..End; DetailedRange N/A). No Goldfish context, no document standard.
Reviewer: egm-comprehension

**What this proposes**

The Critic stops giving one overall Verdict per Claim. In one model call it splits the Claim into Details (each version or number, name, feature, reason, and scope or quantity word) and marks each one as stated or not stated in the Evidence. A pure code function turns those marks into the existing three-value Verdict: all stated means supported, some stated means partly_supported, none stated means unsupported, and zero Details means unsupported. Code also writes the reason, which lists the Details that are not stated so the Researcher's revision can cut them. The same change applies to the Highlights summary check and to the `eval critic` harness. The store, Report, MCP tools and budget stay as they are. Whether it ships depends on one holdout run of qwen3.5:9b, decided in advance: false accept at most 23/78 and false reject at most 2/29. If the run misses, the old Critic is restored and the result is published as a negative finding.

**How the existing system works, per this document**

A "watch" run has a Researcher agent that writes Claims, each backed by Evidence. An Evidence guard checks something about the Evidence (it seems to involve tags within a "window"). A separate local Critic model (qwen3.5:9b) then sees only the Claim and its Evidence, passed as JSON data, and returns a Verdict: supported, partly_supported or unsupported, plus a reason the model writes. A rejected Claim goes back to the Researcher in a revision turn that carries the reason. There are at most 3 checks per Claim. A Claim still rejected after that appears in the Report's Dropped footer. The Report also has three Highlights and a summary. The Critic checks the summary against the Highlight Claims' text, without the guard. If the summary fails, it is dropped and the Highlights are kept. A model error or an invalid reply counts as unsupported. Each Verdict and its reason are stored and can be read over MCP. A separate eval (`eval critic`) scores Critic models against a labelled set split into dev and holdout. It reports false-accept and false-reject rates, counts parse failures as wrong, and resumes from checkpoints keyed by a prompt hash. Recorded fixtures make offline replay tests possible.

---

## Findings

### 1. Major: "passing" and the two rates are never defined
- **Affected scope:** Problem Statement (line 9), User Stories 1-3 and 25, Ship gate (line 74), Seam 1 (line 82).
- The document never says which Verdict values count as "passing" a Claim, or how "false accept" and "false reject" are computed from three values.
- Line 9 says the Critic "passes" 43 of 78 Claims "that the labels call not supported", and says most of them are partly supported. That suggests "not supported" covers both partly_supported and unsupported.
- Stories 1-3 say a Claim with one invented Detail should be "ruled not supported", but the rule (line 62) gives such a Claim partly_supported.
- Seam 1 says "one not stated → the Claim is revised", which implies partly_supported is treated as a rejection.
- Story 6 says the three values "keep their meaning" but never states that meaning.
- A reader cannot tell whether only `supported` reaches the Report, whether the eval scores a binary accept/reject or an exact three-class match, or what the labels look like (binary or three-class). The ship bar depends on this definition.

### 2. Major: the ship bar is not explained
- **Affected scope:** Ship gate bar (Story 25, line 74).
- The 29 in 2/29 is not explained. It is presumably the number of holdout rows labelled supported, but that is never stated.
- The current Critic's baseline false-reject rate is not given, so a reader cannot tell whether 2/29 is an improvement, the same level, or an allowed regression.
- There is no explanation of how 23/78 was chosen. "Set in advance" says when the bar was fixed, not why it is the right bar.

### 3. Major: the spec doesn't say why the new design should fix the problem
- **Affected scope:** Solution / Implementation Decisions as a whole.
- The Problem Statement names the Critic model as the weak link, but the new design still relies on the same model to list every Detail.
- If the model leaves the invented version or reason out of its Detail list, every listed Detail is stated and the Claim is supported. The document never discusses this failure mode.
- It does not explain why splitting and marking should be more reliable than an overall judgement. Presumably that reasoning is in ADR-0019, which is referenced but not summarised. Without it, the core rationale is not self-contained.

### 4. Major: the Watcher steps have no order, and the revert scope is incomplete
- **Affected scope:** Ship gate (lines 71-74), Fixtures (line 75), Testing Decisions (lines 88-89).
- The build changes tests (helpers in `test_graph.py` and `test_highlights.py`, and black-box suites 01, 02b, 03, 08 and 17), and the Fixtures section re-records the replay and eval fixtures in the new reply shape.
- The ship gate's failure path says only to "revert the Critic to the old prompt and schema". It does not say whether the migrated tests and re-recorded fixtures are also reverted, or whether fixtures are recorded before or after the gate.
- A reader following the steps could end up with old-shape code and new-shape fixtures, or could spend the OpenRouter daily cap re-recording eval fixtures for a change that is then rejected.

### 5. Major: how truncation is detected is not stated
- **Affected scope:** line 66, Story 12, Further Notes (line 103).
- The document says a reply truncated at max_tokens counts as a reply that "doesn't validate", but not how truncation is detected: checking a stop or done reason, or relying on truncated JSON failing validation.
- The reference to the "`ollama-truncated-tool-calls` lesson" suggests a known trap, perhaps truncated output that still parses, but the lesson is not linked or summarised.
- A builder cannot tell whether new code is needed or whether existing behaviour already covers this.

### 6. Major: many project terms are undefined
- **Affected scope:** throughout (lines 5, 9, 15, 33, 67, 70, 79-89, 96).
- Line 5 points to a glossary but gives no path, and none of the glossary terms are defined in the document: Claim, Evidence, Verdict and Critic. Detail is called "new" and gets only an operational definition inside the prompt bullet (line 68).
- Other undefined terms:
  - Watcher (the human operator? the same role that runs the Watcher steps?)
  - Researcher, Report, Highlights / Highlight Claims / summary, Dropped footer
  - the Evidence guard / "the guard"
  - `TAG_NOT_IN_WINDOW`
  - the store, `ClaimRecord`, the branch graph, the revise loop
  - "the budget" and its bounds, `run_watch`
  - the labelled set, labels, dev and holdout splits, "the audit" and "a third audit"
  - `PARSE_FAILURE`, checkpoint, prompt hash
  - the `thin` fixture, "Seam 2 of watch-v1"
  - builder and black-box tester roles, the "ticket 09" precedent
  - ADR-0010 and ADR-0003 (both glossed briefly inline, which is acceptable)
- Most can be guessed from context. The guard, the budget, the labels and audits, and the checkpoint mechanism cannot be guessed reliably.

### 7. Nit: the three eval models are never named
- **Affected scope:** lines 28, 44, 104 ("all three eval models", "the hosted eval model").
- Only qwen3.5:9b is named. "The hosted eval model reasons before answering" and its "6 parse failures at baseline" refer to a model the reader cannot identify.

### 8. Nit: "written by code" overstates it
- **Affected scope:** Story 10, line 62.
- The reason embeds the model-written Detail strings verbatim, and those strings reach the Researcher's revision turn. The claim that the reason "can't contradict the marks" holds; "written by code" overstates it.
- The document does not say whether a Detail containing `;` (the separator) needs escaping.

### 9. Nit: "Seam 2" names two different things
- **Affected scope:** lines 80, 86, 89 ("Seam 1", "Seam 2", "Seam 2 of watch-v1").
- "Seam 2" names both this spec's eval-replay seam and a different seam in watch-v1, so the same label means two different test boundaries.

### 10. Nit: checks, revisions and Highlights calls are not related
- **Affected scope:** Story 15, line 70.
- "At most 3 checks per Claim" is given as the budget bound, and "the revision limit" is listed separately as unchanged. Their relationship is not stated: whether 3 checks means 1 initial check plus 2 revisions, and how many Highlights calls there are.

Not checked: by instruction, the reviewer did not read ADR-0019, the glossary, CLAUDE.md or the code. Several gaps, especially findings 3 and 5, may be answered there.

Risk: findings 1 and 4 affect correctness, not just clarity. An unclear definition of false accept makes the pre-registered ship bar ambiguous. An unclear revert scope can leave the repository with code in one reply shape and fixtures in the other.

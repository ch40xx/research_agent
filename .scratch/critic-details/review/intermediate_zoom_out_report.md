# Stage 8: Intermediate Zoom Out

Status: done. Verdict: pass with changes, no blockers. All findings were resolved under auto accept, except Nit 6, which was declined.

Reviewer: egm-zoom-out (Goldfish). Context: ADR-0019, GLOSSARY, ADR-0003, ADR-0010, watch-v1 spec, Stage 5 report and review history.

## Findings and resolution

- **Major 1: the coverage-check tokeniser is over-specified.** It grew in rounds 2, 4 and 5: a dash rule, a 20-character strip set, four ordered steps and 17 or more unit forms. **Applied:** one rule. After `normalise`, drop any `,` between digits; a token is a match of `\d+(?:\.\d+)*`.
  - Checked against `evals/labelled.jsonl`: 93 of the 158 Claims contain digit tokens. The most common digit-bearing pieces are compound tags such as `langchain-anthropic==1.7.11` (4), `langchain-openai==1.8.2` (3), `gpt-6.2` (2), `e2b` and `s3`. The old tokeniser would have made the Critic copy `langchain-anthropic==1.7.11` exactly. The regex reduces it to `1.7.11`.
  - Every example in the spec was checked against the real `normalise`.
- **Major 2: the README-only holdout runs of gemma4:12b and the hosted model are scope creep.** Neither model is a candidate Critic. **Applied:** both runs cut, along with their commit lines and the Further Notes line on the models.
- **Nit 3: two overlapping holdout start checks.** **Applied:** only the same-commit check on `src/` is kept. It already covers the hash.
- **Nit 4: the reason for deferring the pre-check also applies to the coverage check.** **Applied:** the spec now uses ADR-0019's reason: the pre-check can't catch an added reason or scope word, and it compares the Claim against Evidence text that the prompt can't steer.
- **Nit 5: the label-noise caveat appears in five places.** **Applied:** the "not amended" bullet is removed, and steps 4 and 5 now point to Risks > Label noise.
- **Nit 6: the user stories repeat the Interfaces and the gate.** **Declined:** the story format is the project's convention, and the duplicated stories cost nothing to build.

## Kept, as the reviewer advised

The supported reason that lists its Details; the empty-Details and truncation handling; the project-name prompt rule; the two-attempt model-error miss rule; the miss tag; the reasoning-on alternative; the explicit test lists.

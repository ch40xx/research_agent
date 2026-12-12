# 02: The Critic eval applies the number pre-check before the Critic

**What to build:** `research-agent eval critic` checks every row of the chosen split with the number rule from ticket 01 first. A row that fails scores `unsupported` with no model call; the rest are judged by the Critic as before. The results file gains `pre_check: {rejected, rejected_supported}`. Spec: `.scratch/number-pre-check/spec.md` (Critic eval stories 14-16, Implementation Decisions: Critic eval, results file, existing tests, replay fixtures).

**Blocked by:** 01

**Status:** ready-for-agent

- [ ] The rule (imported from the guard module) runs on every split row before the per-model loop; failing rows never enter the checkpointed loop; the checkpoint stamp and `prompt_sha256` are unchanged.
- [ ] Each row's outcome is the pre-check's if it failed, else the Critic's, in set order; scoring unchanged.
- [ ] Results file has top-level `pre_check: {"rejected": k, "rejected_supported": m}` over the split's rows (`rejected_supported` = rows labelled supported that the rule rejected); zero counts when nothing fails.
- [ ] Eval tests with a fake LLM: a failing row makes no model call and scores unsupported; `pre_check` counts are right (incl. zero); passing rows scored as before.
- [ ] The eval tests' labelled-set helper (`claim r<i>` with Evidence `ev`) gets fake data that still passes the rule, so existing tests keep testing what they did; assertions unchanged.
- [ ] The eval replay fixture test computes expected scores by applying the pre-check first; the fixture is not re-recorded.
- [ ] Check passes: `uv run ruff check . && uv run ruff format --check . && uv run pytest -q`.

## Contract
- CLI: `research-agent eval critic --set <labelled.jsonl> --split dev|holdout --models <m1,m2>` (with `--replay DIR` for offline runs); or `research_agent.evals.run_critic_eval(set_path, split, models, llm, results_dir)` with a fake LLM.
- Observe: which rows reach the LLM, per-model `false_accept`/`false_reject` in the results JSON, and its top-level `pre_check: {"rejected": k, "rejected_supported": m}`.

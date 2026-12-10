# 15: Don't disable reasoning for hosted models (bug)

**What broke:** `make record-eval-fixture` (2026-12-10): both local models recorded 6/6, then every call to `openrouter:meta/muse-ember-1.1:free` failed with `400 - Reasoning is mandatory for this endpoint and cannot be disabled.` The client (`llm/client.py`, ~line 133) sends `reasoning_effort="none"` on every call unless `thinking=True`. That was added for qwen3.5 on Ollama.

Spec: Ports > LLM port (sentence added 2026-12-10). User: free models only, no paid calls.

**Blocked by:** none.

**Status:** ready-for-agent

- [ ] A model built through the provider branch of `spec_config` (`provider:name` with `<PROVIDER>_BASE_URL` set) gets no `reasoning_effort` in its request. Local Ollama models keep `reasoning_effort="none"` exactly as now.
- [ ] Decide "hosted" where the config is built (the provider branch knows it), not by matching model names or URLs in the client.
- [ ] If `role_config` can also produce a hosted model (role env vars), it follows the same rule; otherwise leave it.
- [ ] Tests (no network): a hosted spec's request kwargs have no `reasoning_effort`; a local spec's still have `"none"`; `thinking=True` behaviour unchanged.
- [ ] No other request changes.

**Watcher step (outside the checklist):** re-run `make record-eval-fixture`. Free OpenRouter models have daily request caps; the eval resumes from its checkpoint on rerun.

# Reasoning is turned off only for local Ollama models

The client sends `reasoning_effort="none"` because `qwen3.5` thinks by default and can spend the whole token budget thinking. The D10 eval model (`openrouter:meta/muse-ember-1.1:free`) rejects any request that disables reasoning. A `ModelConfig.hosted` flag, set only where a `provider:name` spec is resolved, skips the setting for hosted models.

## Considered Options
- Match the base URL or model name in the client: rejected. A heuristic in the wrong layer; the config builder is the one place that knows a model is hosted.
- A per-model reasoning setting in `.env`: rejected for now. An option nobody needs yet.
- Pick a different free hosted model: rejected. Free models change often, and the user can't use paid ones.

## Consequences
- The hosted Critic reasons and the local ones don't, so the eval compares models in their default modes, not like for like.
- Reasoning can exhaust `max_tokens` (2048): 6 of 107 hosted replies in the first eval had no verdict and count as wrong in both rates.
- A hosted model configured through the per-role `<ROLE>_BASE_URL` variables is not detected (shortcut in `config.py`).

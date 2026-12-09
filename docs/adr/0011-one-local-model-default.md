# qwen3.5:9b is the default for both Researcher and Critic; other Critics are eval arms

On a 16 GB GPU, two different local models plus parallel per-Seed contexts don't fit in VRAM together, and Ollama would swap models mid-run. So both roles default to `qwen3.5:9b` (with `reasoning_effort="none"`, as in Project 1), set per role by `RESEARCHER_MODEL` and `CRITIC_MODEL`. Self-agreement, where a Critic leniently passes text from its own model, is measured rather than assumed: the eval runs the Critic as qwen3.5:9b, as gemma4:12b (a different family) and as one hosted non-Claude model.

## Considered Options
- qwen Researcher with a gemma Critic by default: rejected for now. About 14 GB of weights plus contexts causes model swaps and latency spikes. Revisit if the eval shows a large self-agreement gap.
- gpt-oss:20b for both: rejected. At 13 GB it leaves room for only one or two contexts, so the fan-out would barely run in parallel.

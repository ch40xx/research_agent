## 01 skeleton-and-llm-client
- decision: own retries (SDK max_retries=0); semaphore wraps one HTTP attempt, backoff outside | why: timeout measures server work only | rejected: SDK built-in retries (sleep inside the call)
- decision: `provider:name` only when `<PROVIDER>_BASE_URL` set, else whole string is an Ollama name | why: `qwen3.5:9b` has a colon | rejected: always split on first colon
- decision: hosted models via client_for_model get context_length=None (shortcut: no overflow warning) | why: no per-provider context var in contract
- decision: semaphore size read once at import, not per client_for call | why: "client-wide" means one shared instance; per-call reads would mint separate semaphores | rejected: read-at-call (tester flagged; judged against spec)
- gotcha: ruff format rewrote spec.md code block → `.scratch` added to ruff extend-exclude
- gotcha: chat max_tokens 512 → 2048 (submit_claims would truncate at 512)
- open: malformed tool-call JSON raises json.JSONDecodeError out of chat() → decide in 02b
- interview q: why a semaphore in your own process instead of the server queue + SDK timeout?
- interview q: how do you tell a slow-server timeout from queueing behind your own calls?

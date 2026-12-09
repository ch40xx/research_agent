# 01: Project skeleton and LLM client with per-role models

**What to build:** Setup work before the first end-to-end slice:
- create the Python project;
- copy in Project 1's LLM client (ADR-0007);
- extend the client so the Researcher and Critic each get their own model, base URL and key;
- add tool calling;
- let the eval build a client for any named model.

Every model call in the project goes through this one client. Spec: Ports > LLM port; Interfaces > Names and paths, Ports. Stories 29, 30, 46.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] Python 3.12 project with `uv`:
  - package `research_agent` under `src/research_agent/`;
  - console script `research-agent` (argparse; a stub `--help` is enough here).

  The check command passes with at least one test.
- [ ] Copy from Project 1 (read-only):
  - `/home/ch40xx/Projects/triage_agent/src/triage_agent/llm/client.py`
  - `/home/ch40xx/Projects/triage_agent/src/triage_agent/config.py`
  - `/home/ch40xx/Projects/triage_agent/tests/test_llm_client.py`
- [ ] Keep:
  - `chat` and `chat_structured`;
  - `thinking=False`, which sends `reasoning_effort="none"` (ADR-0011);
  - the price table: an unknown model gives `est_cost_usd = None`;
  - timeouts and retries;
  - the test fakes `make_response` and `fake_client`.
- [ ] Drop `embed`, the `LLM_BACKEND=subagent` path and `answers.py`.
- [ ] `client_for(role)`, for `researcher` and `critic`, reads these variables:
  - `<ROLE>_MODEL`, `<ROLE>_BASE_URL`, `<ROLE>_API_KEY`;
  - `<ROLE>_TIMEOUT_S` (default 120);
  - `<ROLE>_CONTEXT_LENGTH` (default 4096).

  The defaults are local Ollama at `http://localhost:11434/v1` with model `qwen3.5:9b`.
- [ ] `client_for_model(spec)` builds a client for a named model:
  - a bare `name` is local Ollama;
  - `provider:name` reads `<PROVIDER>_BASE_URL` and `<PROVIDER>_API_KEY`.

  The Critic eval (ticket 13) uses this.
- [ ] Tool calling:
  - `chat` accepts tool definitions;
  - it returns tool calls with their JSON arguments already parsed into a dict;
  - extend `make_response` so it can build `tool_calls`.
- [ ] Every call goes through one client-wide semaphore of size `LLM_MAX_CONCURRENCY` (default 1, matching Ollama's default `OLLAMA_NUM_PARALLEL=1`). The timeout then covers only the server's work.
- [ ] Each call logs one record with these fields:
  - `model`, `input_tokens`, `output_tokens`, `latency_ms`, `est_cost_usd`.

  The token field names differ from Project 1's `prompt_tokens`/`completion_tokens` on purpose.
- [ ] The client logs a warning when a call's `input_tokens >= <ROLE>_CONTEXT_LENGTH`.
- [ ] Secrets:
  - read from environment variables, which `.env` may set;
  - the Makefile passes `--env-file .env` to `uv run` (Project 1's Makefile line 5 pattern);
  - `.env.example` lists every variable;
  - nothing is hard-coded or committed.
- [ ] Dependencies are as in Interfaces > Names and paths, each with a one-line reason as a comment in `pyproject.toml`.
- [ ] Unit tests mock completions and make no network calls. They cover:
  - per-role selection;
  - `client_for_model`;
  - the log fields;
  - a tool-call round trip;
  - the context-length warning;
  - the semaphore limiting concurrent calls.

## Contract
- `research_agent.llm.client` exposes `client_for(role)` and `client_for_model(spec)`.
- `client.chat(messages, tools=None)` returns a `ChatResult` (Interfaces > Ports) with `parsed=None`.
- `client.chat_structured(messages, schema)` returns the validated pydantic object, or `None` when the reply doesn't validate.
- Log record fields: `model`, `input_tokens`, `output_tokens`, `latency_ms`, `est_cost_usd`.
- Env vars:
  - `RESEARCHER_*` / `CRITIC_*`: `MODEL`, `BASE_URL`, `API_KEY`, `TIMEOUT_S`, `CONTEXT_LENGTH`;
  - `LLM_MAX_CONCURRENCY`;
  - `<PROVIDER>_BASE_URL`, `<PROVIDER>_API_KEY`.
- Check command: `uv run ruff check . && uv run ruff format --check . && uv run pytest -q`.

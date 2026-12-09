# Project 1's client and eval helpers are copied in, not shared as a package

`llm/client.py` and the eval helpers (metrics, report, runner) are copied from triage_agent into `src/research_agent/` and adapted. This project needs per-role models (Researcher and Critic) and tool calling, which would force changes to a shipped repo if the code were shared. Extract a shared package once a third project needs the same code (rule of three).

## Considered Options
- A shared "agent-kit" package used by both repos: deferred to Project 3.
- Importing triage_agent directly: rejected. It drags in Project 1's dependency tree and domain code.

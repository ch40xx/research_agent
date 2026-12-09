# Runs start from the CLI only; the MCP server is read-only

A run (`research-agent run <watch file>`) takes minutes on a local model, costs money on a hosted one, and writes the Report and Claims. So only the CLI starts runs, and weekly scheduling is the user's cron or systemd timer, not app code. The MCP server only reads what's stored (list_watches, get_report, search_claims), so any agent can ask what moved without starting a run.

## Considered Options
- `run_watch` as an MCP background task: deferred. It needs the fastmcp_tasks extension, a Docket worker, an idempotency key per (Watch, window), and a client that supports MCP tasks.
- A blocking `run_watch`: rejected. Clients time out long before a local-model run finishes.
- A FastAPI service with a built-in scheduler: rejected for v1. It's a long-running process and scheduler code for a single user.

## Consequences
- No human-approval gate in v1, despite the CLAUDE.md rule for side-effecting tools. Every external call only reads, and the only writes are the local Report and SQLite. A run is idempotent on (Watch, window end date): a re-run replaces that run's Report and Claims. Approval gates return with Project 3's real external writes.

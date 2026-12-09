.PHONY: install lint fmt test smoke run record-fixture

# load .env only if it exists; uv errors on a missing --env-file
ENV_FILE := $(if $(wildcard .env),--env-file .env,)

install:
	uv sync --locked

lint:
	uv run ruff check .
	uv run ruff format --check .

fmt:
	uv run ruff check --fix .
	uv run ruff format .

test:
	uv run pytest -q

# needs ollama running locally with the default model pulled, and network for GitHub
smoke:
	uv run $(ENV_FILE) pytest -q -m ollama

run:
	uv run $(ENV_FILE) research-agent

# watcher step: needs ollama, GITHUB_TOKEN optional, TAVILY_API_KEY; overwrites the thin recording
record-fixture:
	uv run $(ENV_FILE) research-agent run tests/fixtures/watch.toml --end-date 2026-12-06 --record tests/fixtures/replay/thin

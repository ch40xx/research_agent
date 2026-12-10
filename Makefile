.PHONY: install lint fmt test smoke run record-fixture eval record-eval-fixture

# load .env only if it exists; uv errors on a missing --env-file
ENV_FILE := $(if $(wildcard .env),--env-file .env,)
EVAL_MODELS ?= qwen3.5:9b,gemma4:12b,openrouter:meta/muse-ember-1.1:free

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

# needs ollama with both local models and OPENROUTER_* in .env; the free model is rate-limited, rerun resumes
eval:
	uv run $(ENV_FILE) research-agent eval critic --set evals/labelled.jsonl --split holdout --models $(EVAL_MODELS)

# watcher step: same needs as eval; overwrites the eval recording
record-eval-fixture:
	uv run $(ENV_FILE) research-agent eval critic --set tests/fixtures/labelled.jsonl --split holdout --models $(EVAL_MODELS) --record tests/fixtures/replay/eval

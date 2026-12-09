.PHONY: install lint fmt test run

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

run:
	uv run $(ENV_FILE) research-agent

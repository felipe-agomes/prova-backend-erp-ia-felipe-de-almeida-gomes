.DEFAULT_GOAL := check
.PHONY: install dev lint format typecheck test check

install:
	uv sync --locked

dev:
	uv run uvicorn app.main:app --reload

lint:
	uv run ruff check .

format:
	uv run ruff format .

typecheck:
	uv run pyright

test:
	uv run pytest

check: lint typecheck test

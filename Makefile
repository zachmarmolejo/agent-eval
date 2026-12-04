SPLIT ?= full
MODEL ?= fake
ARGS ?=

.PHONY: test eval smoke lint

test:
	uv run pytest -q

eval:
	uv run agent-eval run --split $(SPLIT) --model $(MODEL) $(ARGS)

lint:
	uv run ruff check src/ tests/
	uv run ruff format --check src/ tests/

smoke:
	uv run agent-eval run --split smoke --model fake

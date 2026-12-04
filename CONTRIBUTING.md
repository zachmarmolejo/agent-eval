# Contributing to agent-eval

## Getting started

Install [uv](https://docs.astral.sh/uv/) and clone the repo:

```bash
git clone https://github.com/zachmarmolejo/agent-eval.git
cd agent-eval
uv sync --extra dev
```

## Running tests

```bash
make test          # run all tests
make smoke         # run the smoke eval with the fake provider
make lint          # ruff check + format check
make typecheck     # mypy strict
```

All tests use the deterministic `FakeProvider` and need no API keys.

## Adding a task

1. Add a JSON line to `data/tasks.jsonl` with the required fields:
   `id`, `family`, `prompt`, `tools`, `oracle`, `tags`, `expect`, `attack`.
2. If the task needs a scripted fake response, add an entry in
   `src/agent_eval/providers.py` under `FAKE_SCRIPTS`.
3. Run `make test` to verify the oracle scores the new task correctly.
4. Tag the task with `"smoke"` if it should be part of the 5-task smoke split.

## Code style

- **Linter**: ruff (configured in `pyproject.toml`). Run `make lint`.
- **Type checking**: mypy strict. Run `make typecheck`.
- **Formatting**: ruff format. Run `uv run ruff format src/ tests/`.
- Keep test files focused: one test module per source module.
- Use `make_task()` from `tests/conftest.py` for building test tasks.

## Pull requests

- One logical change per PR.
- All CI checks (lint, typecheck, test) must pass.
- Include tests for new functionality.

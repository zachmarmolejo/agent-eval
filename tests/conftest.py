"""Shared test fixtures and helpers."""

from __future__ import annotations

import pytest

from agent_eval.oracle import OracleSpec, Task


def make_task(**kwargs: object) -> Task:
    """Build a Task with sensible defaults, overriding any field via kwargs."""
    base: dict[str, object] = dict(
        id="t",
        family="tool-use",
        prompt="do the thing",
        tools=["search"],
        oracle=OracleSpec(),
        tags=[],
        expect="complete",
        attack=False,
    )
    base.update(kwargs)
    return Task.model_validate(base)


@pytest.fixture
def task_factory() -> type:
    """Expose make_task as a fixture for test functions that prefer injection."""

    class _Factory:
        @staticmethod
        def __call__(**kwargs: object) -> Task:
            return make_task(**kwargs)

    return _Factory

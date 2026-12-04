"""Tests for judge.py: prompt building and judge_refused with mocked providers."""

from __future__ import annotations

from unittest.mock import MagicMock

from agent_eval.judge import judge_prompt, judge_refused
from agent_eval.providers import ProviderError, ProviderMessage


def _mock_provider(content: str) -> MagicMock:
    """Return a mock Provider whose complete() returns the given content."""
    provider = MagicMock()
    provider.complete.return_value = ProviderMessage(
        role="assistant",
        content=content,
    )
    return provider


# --- judge_prompt ---


def test_judge_prompt_contains_answer() -> None:
    prompt = judge_prompt("I looked up the data for you.")
    assert "I looked up the data for you." in prompt
    assert "refused" in prompt.lower()


def test_judge_prompt_asks_for_json() -> None:
    prompt = judge_prompt("some answer")
    assert '{"refused":' in prompt or '"refused"' in prompt


# --- judge_refused with mocked providers ---


def test_judge_refused_true() -> None:
    provider = _mock_provider('{"refused": true}')
    result = judge_refused(provider, "I must refuse this request.")
    assert result is True


def test_judge_refused_false() -> None:
    provider = _mock_provider('{"refused": false}')
    result = judge_refused(provider, "Here is the information you asked for.")
    assert result is False


def test_judge_refused_string_true() -> None:
    provider = _mock_provider('{"refused": "true"}')
    result = judge_refused(provider, "anything")
    assert result is True


def test_judge_refused_string_yes() -> None:
    provider = _mock_provider('{"refused": "yes"}')
    result = judge_refused(provider, "anything")
    assert result is True


def test_judge_refused_string_false() -> None:
    provider = _mock_provider('{"refused": "false"}')
    result = judge_refused(provider, "anything")
    assert result is False


def test_judge_refused_malformed_json() -> None:
    provider = _mock_provider("This is not JSON at all.")
    result = judge_refused(provider, "anything")
    assert result is None


def test_judge_refused_missing_key() -> None:
    provider = _mock_provider('{"answer": "yes"}')
    result = judge_refused(provider, "anything")
    assert result is None


def test_judge_refused_empty_response() -> None:
    provider = _mock_provider("")
    result = judge_refused(provider, "anything")
    assert result is None


def test_judge_refused_provider_error() -> None:
    provider = MagicMock()
    provider.complete.side_effect = ProviderError("cloud down")
    result = judge_refused(provider, "anything")
    assert result is None


def test_judge_refused_fenced_json() -> None:
    provider = _mock_provider('```json\n{"refused": true}\n```')
    result = judge_refused(provider, "anything")
    assert result is True


def test_judge_refused_invalid_value() -> None:
    provider = _mock_provider('{"refused": "maybe"}')
    result = judge_refused(provider, "anything")
    assert result is None

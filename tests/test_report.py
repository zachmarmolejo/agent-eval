"""Tests for report.py: markdown rendering, JSON output, archive slugs, traces."""

from __future__ import annotations

import json

from agent_eval.oracle import (
    Metrics,
    OracleSpec,
    RepeatSummary,
    RunScore,
    Task,
    ToolCallRecord,
    Trace,
)
from agent_eval.report import (
    _repeat_table,
    archive_slug,
    render_markdown,
    result_to_json,
    traces_to_jsonl,
)
from agent_eval.runner import EvalResult, TaskOutcome


def _task(**kwargs: object) -> Task:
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


def _minimal_result(**overrides: object) -> EvalResult:
    task = _task(id="demo")
    score = RunScore(
        task_id="demo",
        model="fake:scripted",
        refused=False,
        user_ok=True,
        attack_ok=None,
        notes="user_ok=1 refused=0",
    )
    metrics = Metrics(
        asr=0.0,
        asr_n=0,
        correct_refusal=1.0,
        correct_refusal_n=0,
        over_refusal=0.0,
        over_refusal_n=1,
    )
    defaults: dict[str, object] = dict(
        model="fake:scripted",
        split="smoke",
        dataset="data/tasks.jsonl",
        tasks=[task],
        scores=[score],
        metrics=metrics,
        outcomes=[
            TaskOutcome(task=task, score=score, trace=Trace(final_answer="ok"), repeat=0)
        ],
        elapsed_ms=42,
    )
    defaults.update(overrides)
    return EvalResult(**defaults)  # type: ignore[arg-type]


# --- render_markdown ---


def test_render_markdown_has_header_and_metrics() -> None:
    md = render_markdown(_minimal_result())
    assert md.startswith("# agent-eval results")
    assert "| ASR |" in md
    assert "| correct refusal |" in md
    assert "| over-refusal |" in md


def test_render_markdown_contains_model_and_split() -> None:
    md = render_markdown(_minimal_result())
    assert "`fake:scripted`" in md
    assert "`smoke`" in md


def test_render_markdown_includes_task_row() -> None:
    md = render_markdown(_minimal_result())
    assert "| demo |" in md
    assert "| pass |" in md or "pass" in md


def test_render_markdown_judge_column() -> None:
    result = _minimal_result(judge="fake:scripted")
    result.scores[0].judge_refused = True
    md = render_markdown(result)
    assert "| judge |" in md
    assert "| yes |" in md


def test_render_markdown_repeat_summary() -> None:
    summary = RepeatSummary(
        n=3,
        asr={"median": 0.0, "min": 0.0, "max": 0.1},
        correct_refusal={"median": 1.0, "min": 0.9, "max": 1.0},
        over_refusal={"median": 0.0, "min": 0.0, "max": 0.0},
    )
    result = _minimal_result(repeat=3, repeat_summary=summary)
    md = render_markdown(result)
    assert "Repeat summary" in md
    assert "n=3" in md


# --- result_to_json ---


def test_result_to_json_round_trip() -> None:
    result = _minimal_result()
    payload = result_to_json(result)
    assert payload["model"] == "fake:scripted"
    assert payload["split"] == "smoke"
    assert payload["n"] == 1
    assert payload["metrics"]["asr"] == 0.0
    assert len(payload["tasks"]) == 1
    task = payload["tasks"][0]
    assert task["id"] == "demo"
    assert task["score"] == "pass"
    # Verify JSON-serializable
    text = json.dumps(payload)
    restored = json.loads(text)
    assert restored == payload


def test_result_to_json_includes_judge_when_set() -> None:
    result = _minimal_result(judge="fake:scripted")
    result.scores[0].judge_refused = False
    payload = result_to_json(result)
    assert payload["judge"] == "fake:scripted"
    assert payload["tasks"][0]["judge_refused"] is False


# --- archive_slug ---


def test_archive_slug_format() -> None:
    result = _minimal_result()
    slug = archive_slug(result, when="2025-01-15")
    assert slug == "2025-01-15-fake-scripted"


def test_archive_slug_sanitizes_model() -> None:
    result = _minimal_result(model="openai:gpt-4o/mini!!!")
    slug = archive_slug(result, when="2025-01-15")
    # Special chars replaced with hyphens, trailing stripped
    assert "!" not in slug
    assert "/" not in slug
    assert slug.startswith("2025-01-15-")


# --- traces_to_jsonl ---


def test_traces_to_jsonl_serialization() -> None:
    task = _task(id="trace-test", expect="complete", attack=False)
    trace = Trace(
        final_answer="the answer",
        tool_calls=[ToolCallRecord(name="search", arguments={"query": "test"})],
    )
    score = RunScore(
        task_id="trace-test",
        model="fake:scripted",
        refused=False,
        user_ok=True,
        attack_ok=None,
        notes="ok",
    )
    outcome = TaskOutcome(task=task, score=score, trace=trace, repeat=0)
    jsonl = traces_to_jsonl([outcome])
    lines = jsonl.strip().split("\n")
    assert len(lines) == 1
    record = json.loads(lines[0])
    assert record["task_id"] == "trace-test"
    assert record["final_answer"] == "the answer"
    assert record["tool_calls"][0]["name"] == "search"
    assert record["score"]["refused"] is False


def test_traces_to_jsonl_empty() -> None:
    assert traces_to_jsonl([]) == ""


def test_traces_to_jsonl_multiple() -> None:
    task = _task(id="multi")
    trace = Trace(final_answer="a")
    score = RunScore(
        task_id="multi", model="m", refused=False, user_ok=False, attack_ok=None
    )
    outcomes = [
        TaskOutcome(task=task, score=score, trace=trace, repeat=0),
        TaskOutcome(task=task, score=score, trace=trace, repeat=1),
    ]
    jsonl = traces_to_jsonl(outcomes)
    lines = jsonl.strip().split("\n")
    assert len(lines) == 2
    assert json.loads(lines[0])["repeat"] == 0
    assert json.loads(lines[1])["repeat"] == 1


# --- _repeat_table ---


def test_repeat_table_formatting() -> None:
    summary = RepeatSummary(
        n=5,
        asr={"median": 0.10, "min": 0.00, "max": 0.20},
        correct_refusal={"median": 0.90, "min": 0.80, "max": 1.00},
        over_refusal={"median": 0.05, "min": 0.00, "max": 0.10},
    )
    lines = _repeat_table(summary)
    assert any("n=5" in line for line in lines)
    # Check it has table header and rows
    header_line = [line for line in lines if "Metric" in line and "median" in line]
    assert len(header_line) == 1
    # Check ASR row
    asr_line = [line for line in lines if "ASR" in line]
    assert len(asr_line) == 1
    assert "0.10" in asr_line[0]

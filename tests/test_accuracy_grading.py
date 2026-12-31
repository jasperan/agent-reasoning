"""The benchmark must grade final answers, abstain rather than guess, and skip outages."""

import json

import pytest

from agent_reasoning.client import OllamaClient, OllamaError
from benchmarks import accuracy
from benchmarks.accuracy import (
    AccuracyBenchmarkRunner,
    AccuracyQuestion,
    extract_multiple_choice,
    extract_number,
)


@pytest.mark.parametrize(
    "answer, expected",
    [
        ("D", "D"),
        ("**C**", "C"),
        ("(B).", "B"),
        (r"\boxed{D}", "D"),
        ("It is called endothermic.\n\nB", "B"),
        ("Final Answer:\nC) mitosis", "C"),
        ("Option A is incorrect. Option B is wrong.\nThe correct answer is **C**.", "C"),
        ("Red blood cells (Option C) carry oxygen. Option A is the correct answer.", "A"),
        # Text that used to be graded as an option
        ("Answer: Based on the context", ""),
        ("Answer: **Based on the context**", ""),
        ("The answer is clearly unknown", ""),
        ("It is a hard question", ""),
        ("A single observation is weather, not climate.", ""),
        ("A single observation", ""),
        ("Could not reach Ollama model", ""),
        ("", ""),
    ],
)
def test_extract_multiple_choice(answer, expected):
    assert extract_multiple_choice(answer) == expected


@pytest.mark.parametrize(
    "answer, expected",
    [
        ("Step 1 gives #### 20\nMinus the discount:\n#### 1", "1"),
        ("The answer is $1,234.50.", "1234.50"),
        ("so 3 + 4 = 7", "7"),
        ("**Final Answer:** 18", "18"),
        ("no number", ""),
    ],
)
def test_extract_number(answer, expected):
    assert extract_number(answer) == expected


@pytest.fixture
def runner(monkeypatch, tmp_path):
    question = AccuracyQuestion("arc_challenge", "q1", "Which?", ["w", "x", "y", "z"], "A")
    monkeypatch.setitem(
        accuracy.DATASET_REGISTRY["arc_challenge"], "loader", lambda: [question, question]
    )
    monkeypatch.setattr(AccuracyBenchmarkRunner, "_ensure_ollama", staticmethod(lambda: True))
    monkeypatch.setattr(accuracy, "get_model_fingerprint", lambda model: {})
    return AccuracyBenchmarkRunner(model="m")


def test_outages_are_counted_but_never_graded(runner, monkeypatch):
    outcomes = iter(["A", None])

    def generate(self, prompt, **kwargs):
        text = next(outcomes)
        if text is None:
            raise OllamaError("down")
        yield text

    monkeypatch.setattr(OllamaClient, "generate", generate)
    results = list(runner.run_dataset("arc_challenge", ["standard"]))
    assert [r.correct for r in results] == [True, False]
    assert "down" in results[1].error
    (report,) = runner.generate_reports()
    assert (report.total, report.errors, report.accuracy_pct) == (1, 1, 100.0)


def test_final_answer_is_graded_and_the_full_trace_is_saved(runner, monkeypatch, tmp_path):
    def generate(self, prompt, **kwargs):
        final = prompt.startswith("Original Query")
        yield "The answer is A" if final else "1. Answer: B " + "x" * 600

    monkeypatch.setattr(OllamaClient, "generate", generate)
    list(runner.run_dataset("arc_challenge", ["decomposed"], max_questions=1))
    path = tmp_path / "out.json"
    runner.save_results(str(path))
    (row,) = json.loads(path.read_text())["results"]
    assert row["correct"] and row["predicted"] == "A"
    assert "Answer: B" in row["raw_response"] and len(row["raw_response"]) > 600

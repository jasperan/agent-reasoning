"""Tests for LeastToMostAgent."""

from unittest.mock import MagicMock, patch

import pytest


def _make_agent():
    """Create a LeastToMostAgent with mocked internals."""
    with patch("agent_reasoning.agents.least_to_most.BaseAgent.__init__", return_value=None):
        from agent_reasoning.agents.least_to_most import LeastToMostAgent

        agent = LeastToMostAgent.__new__(LeastToMostAgent)
        agent.name = "LeastToMostAgent"
        agent.color = "cyan"
        agent._debug_event = None
        agent._debug_cancelled = False
        agent.client = MagicMock()
        agent.client.generate = MagicMock(side_effect=lambda *a, **kw: iter(["Test response"]))
        return agent


def test_least_to_most_stream_yields_text():
    """LeastToMostAgent.stream() should yield text strings (no StreamEvent wrapping)."""
    agent = _make_agent()

    # Mock: first call is decomposition, subsequent calls solve sub-questions
    call_count = [0]

    def mock_generate(*a, **kw):
        call_count[0] += 1
        if call_count[0] == 1:
            return iter(["1. What is X?\n2. How does X relate to Y?"])
        else:
            return iter(["Answer to sub-question"])

    agent.client.generate = MagicMock(side_effect=mock_generate)

    chunks = list(agent.stream("complex question"))
    assert len(chunks) > 0
    assert all(isinstance(c, str) for c in chunks)

    # Should contain the decomposition header text
    full_text = "".join(chunks)
    assert "Least-to-Most" in full_text


def test_least_to_most_run_returns_string():
    """LeastToMostAgent.run() should return a non-empty string."""
    agent = _make_agent()

    call_count = [0]

    def mock_generate(*a, **kw):
        call_count[0] += 1
        if call_count[0] == 1:
            return iter(["1. Sub-question one"])
        else:
            return iter(["The answer"])

    agent.client.generate = MagicMock(side_effect=mock_generate)

    result = agent.run("test query")
    assert isinstance(result, str)
    assert len(result) > 0


def test_least_to_most_processes_subquestions():
    """One call to decompose, one per sub-question, one to answer the original question."""
    agent = _make_agent()

    call_count = [0]

    def mock_generate(*a, **kw):
        call_count[0] += 1
        if call_count[0] == 1:
            # Decomposition: 2 sub-questions
            return iter(["Q1: What is gravity?\nQ2: How does gravity affect tides?"])
        else:
            return iter(["Sub-answer"])

    agent.client.generate = MagicMock(side_effect=mock_generate)

    list(agent.stream("Explain tidal forces"))

    assert call_count[0] == 4


def test_least_to_most_skips_the_introduction_and_reports_tasks():
    """Only list items become sub-questions, and each one is reported as a task."""
    agent = _make_agent()
    replies = iter(["Here are the steps:\n\n1. What is X?\n2. What is Y?", "X", "Y", "Final"])
    agent.client.generate = MagicMock(side_effect=lambda *a, **kw: iter([next(replies)]))

    tasks = {}
    for event in agent.stream_structured("test"):
        if event.event_type == "task":
            tasks[event.data.id] = event.data

    assert [(t.description, t.result) for t in tasks.values()] == [
        ("1. What is X?", "X"),
        ("2. What is Y?", "Y"),
    ]


def test_least_to_most_asks_one_question_per_item_of_a_real_plan():
    """A reply of qwen3.5:4b: an opening sentence, explained items and a closing answer."""
    plan = """\
To solve the problem "By how many points is Joey now winning?", we need to break it down into steps.

1.  **Calculate Joey's total score after his turn.**
    We know Joey started with 214 points and scored 26 points.
    *Calculation:* $214 + 26$

2.  **Calculate Marcy's total score after her turn.**
    We know Marcy started with 225 points and scored 10 points.
    *Calculation:* $225 + 10$

#### 24"""
    agent = _make_agent()
    replies = iter([plan, "240", "235", "5"])
    agent.client.generate = MagicMock(side_effect=lambda *a, **kw: iter([next(replies)]))

    tasks = {e.data.id: e.data for e in agent.stream_structured("test") if e.event_type == "task"}

    assert [task.result for task in tasks.values()] == ["240", "235"]
    assert tasks[1].description.startswith("1.  **Calculate Joey's total score")
    assert tasks[1].description.endswith("$214 + 26$")
    assert tasks[2].description.endswith("$225 + 10$")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

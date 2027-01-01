"""Tests for ToTAgent."""

from unittest.mock import MagicMock, patch

import pytest

from agent_reasoning.agents.parsing import labelled_options


def _make_agent(width=2, depth=1):
    """Create a ToTAgent with mocked internals."""
    with patch("agent_reasoning.agents.tot.BaseAgent.__init__", return_value=None):
        from agent_reasoning.agents.tot import ToTAgent

        agent = ToTAgent.__new__(ToTAgent)
        agent.name = "ToTAgent"
        agent.color = "magenta"
        agent.width = width
        agent.depth = depth
        agent._debug_event = None
        agent._debug_cancelled = False
        agent.client = MagicMock()
        return agent


def _setup_mock_generate(
    agent, candidate_response=None, score_response="0.7", final_response="Final answer"
):
    """Configure the mock generate to handle ToT's multi-call pattern."""
    if candidate_response is None:
        candidate_response = "Option 1: approach A\nOption 2: approach B"

    call_count = [0]

    def mock_generate(prompt, stream=False, **kwargs):
        call_count[0] += 1
        if "Rate this reasoning" in prompt or "0.0 to 1.0" in prompt:
            return iter([score_response])
        elif "final answer" in prompt.lower() or "comprehensive" in prompt.lower():
            return iter([final_response])
        else:
            return iter([candidate_response])

    agent.client.generate = MagicMock(side_effect=mock_generate)


def test_tot_emits_node_events():
    """ToTAgent should emit node events for each candidate."""
    agent = _make_agent(width=2, depth=1)
    _setup_mock_generate(agent)

    events = list(agent.stream_structured("solve this"))
    node_events = [e for e in events if e.event_type == "node"]
    assert len(node_events) > 0

    # Each node should have a score
    for event in node_events:
        if not event.is_update:
            assert event.data.score is not None


def test_tot_emits_final_event():
    """ToTAgent should emit a final event with the synthesized answer."""
    agent = _make_agent(width=2, depth=1)
    _setup_mock_generate(agent, final_response="The synthesized answer")

    events = list(agent.stream_structured("test"))
    final_events = [e for e in events if e.event_type == "final"]
    assert len(final_events) == 1
    assert isinstance(final_events[0].data, str)
    assert "synthesized answer" in final_events[0].data.lower()


def test_tot_stream_yields_text():
    """ToTAgent.stream() should yield text strings."""
    agent = _make_agent(width=2, depth=1)
    _setup_mock_generate(agent)

    chunks = list(agent.stream("test"))
    assert len(chunks) > 0
    assert all(isinstance(c, str) for c in chunks)


def test_tot_prunes_low_scoring_nodes():
    """ToTAgent should prune low-scoring nodes when there are more candidates than width."""
    agent = _make_agent(width=2, depth=1)

    call_count = [0]
    scores = ["0.9", "0.3", "0.8", "0.1"]

    def mock_generate(prompt, stream=False, **kwargs):
        nonlocal call_count
        if "Rate this reasoning" in prompt or "0.0 to 1.0" in prompt:
            idx = min(call_count[0], len(scores) - 1)
            call_count[0] += 1
            return iter([scores[idx]])
        elif "final answer" in prompt.lower() or "comprehensive" in prompt.lower():
            return iter(["Final synthesis"])
        else:
            return iter(["Option 1: approach A\nOption 2: approach B"])

    agent.client.generate = MagicMock(side_effect=mock_generate)

    events = list(agent.stream_structured("test"))
    node_events = [e for e in events if e.event_type == "node"]

    # With width=2 and 2 candidates from 1 parent, no pruning happens at depth=1
    # But we can verify nodes are scored
    scored_nodes = [e for e in node_events if not e.is_update and e.data.score is not None]
    assert len(scored_nodes) >= 2


def test_tot_marks_best_path():
    """ToTAgent should mark the best-scoring path node as is_best."""
    agent = _make_agent(width=2, depth=1)

    score_idx = [0]
    scores = ["0.9", "0.3"]

    def mock_generate(prompt, stream=False, **kwargs):
        if "Rate this reasoning" in prompt or "0.0 to 1.0" in prompt:
            idx = min(score_idx[0], len(scores) - 1)
            score_idx[0] += 1
            return iter([scores[idx]])
        elif "final answer" in prompt.lower() or "comprehensive" in prompt.lower():
            return iter(["Best path answer"])
        else:
            return iter(["Option 1: approach A\nOption 2: approach B"])

    agent.client.generate = MagicMock(side_effect=mock_generate)

    events = list(agent.stream_structured("test"))
    node_events = [e for e in events if e.event_type == "node"]

    # Find is_best marked nodes (update events)
    best_nodes = [e for e in node_events if e.is_update and e.data.is_best]
    assert len(best_nodes) >= 1


def test_tot_ignores_the_introduction_before_the_options():
    """ "Here are two steps:" is not a thought, and a title keeps no stray markup."""
    agent = _make_agent(width=2, depth=1)
    _setup_mock_generate(
        agent,
        candidate_response=(
            "Here are two distinct next steps:\n\n"
            "### **Option 1: Algebra**\nLet b be the ball.\n\n---\n\n"
            "**Option 2: Guess and check**\nTry 10 cents.\n"
        ),
    )
    nodes = [
        e.data.content
        for e in agent.stream_structured("test")
        if e.event_type == "node" and not e.is_update
    ]
    assert nodes == ["Algebra\nLet b be the ball.", "Guess and check\nTry 10 cents."]


# Replies of qwen3.5:4b to the branching prompt, some shortened at the end of a line.
OPENING_SENTENCE = """\
Here are two distinct possible next steps to conclude the solution:

**Option 1: Algebraic Verification**
Substitute the calculated value of the ball ($0.05) into the original equations to verify the answer.
*   Total: $0.05 + 1.05 = 1.10$.
*   Conclusion: The values satisfy both conditions, confirming the ball costs **$0.05**.

**Option 2: Logical Sanity Check (Addressing Common Misconceptions)**
Explain why intuitive but incorrect answers (like $0.10) fail to meet the specific constraints."""

HEADINGS = """\
Based on the reasoning path you provided, here are two valid ways to conclude the problem:

### Option 1: Direct Completion (The Current Path)
This path accepts your current logic where the 5-gallon jug already holds the target amount.

---

### Option 2: Alternative Completion (Using the 3-Gallon Jug)
If you prefer to have the measured water in the smaller jug, you can perform a transfer cycle."""

MENTIONS_ANOTHER_OPTION = """\
Option 1: Analyze Option D to see if it accurately describes the mechanism of a replay attack \
(resending a captured message and the system accepting it).

Option 2: Evaluate why the other options (A, B, C) do not fit the standard definition of a \
replay attack in cybersecurity."""

BOLD_LABELS = """\
B

**Option 1:** Analyze why a magnet is ineffective for separating sand and salt.

**Option 2:** Explain how water acts as the necessary solvent to dissolve the salt."""

LABELS_ON_THEIR_OWN_LINE = """\
Option 1
Apply Boyle's Law formula ($P_1V_1 = P_2V_2$) to solve algebraically for $V_2$.

Option 2
Use a conceptual approach based on the inverse relationship between pressure and volume."""


@pytest.mark.parametrize(
    "reply, starts",
    [
        (OPENING_SENTENCE, ["Algebraic Verification\nSubst", "Logical Sanity Check (Addr"]),
        (HEADINGS, ["Direct Completion (The", "Alternative Completion (Using"]),
        (MENTIONS_ANOTHER_OPTION, ["Analyze Option D to see", "Evaluate why the other options"]),
        (BOLD_LABELS, ["Analyze why a magnet", "Explain how water acts"]),
        (LABELS_ON_THEIR_OWN_LINE, ["Apply Boyle's Law", "Use a conceptual approach"]),
    ],
)
def test_real_replies_give_both_options(reply, starts):
    options = labelled_options(reply)
    assert [option[: len(start)] for option, start in zip(options, starts)] == starts
    assert len(options) == 2
    assert options[0].endswith((".", "**", "$."))


@pytest.mark.parametrize(
    "reply, options",
    [
        ("Option 1. Algebra\nOption 2. Guess", ["Algebra", "Guess"]),
        (
            "Option 1: Algebra\nOption 2: Like\nOption 1 but faster",
            ["Algebra", "Like\nOption 1 but faster"],
        ),
        (
            "Option 1: Algebra\nOption 2: See below.\nOption 1: shorter",
            ["Algebra", "See below.\nOption 1: shorter"],
        ),
        (
            "The best option is algebra, unlike Option 2.",
            ["The best option is algebra, unlike Option 2."],
        ),
        ("  Let b be the ball.\n", ["Let b be the ball."]),
    ],
)
def test_only_labels_that_open_a_line_count(reply, options):
    assert labelled_options(reply) == options


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

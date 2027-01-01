"""Steps and answer are returned apart, and the answer is not returned twice."""

import random

import pytest

from agent_reasoning.agents import AGENT_MAP
from agent_reasoning.agents.parsing import AnswerSplitter, stated_answer

STEPS = "Step 1: Add them.\n300 + 46 = 346\n\nStep 2: Check the sum.\n\n"


@pytest.mark.parametrize(
    "answer",
    [
        "#### 276",
        "Answer: D",
        "**Answer: D**",
        "C",
        "(C)",
        "29,842",
        "**$34.00**",
        "Final Answer: 42",
        "### Final Answer\nThe deployment finishes at **00:46**.\n\nThat is after midnight.",
        "**Final Answer:**\n\nUse a queue.\n\n1. It is simple.\n2. It is fast.",
        "**Step 3: Final Answer**\n42",
    ],
)
def test_a_stated_answer_is_found_however_it_arrives(answer):
    assert stated_answer(STEPS + answer + "\n") == answer
    rng = random.Random(answer)
    for _ in range(50):
        splitter, parts, rest, chunks = AnswerSplitter(), [], STEPS + answer, 0
        while rest:
            size = rng.randint(1, 12)
            parts += splitter.feed(rest[:size])
            rest = rest[size:]
            chunks += 1
        parts += splitter.close()
        # Callers count them as tokens. One that runs over a line end may become two.
        assert chunks <= len(parts) <= chunks + (STEPS + answer).count("\n")
        assert "".join(text for text, _ in parts) == STEPS + answer
        assert "".join(text for text, is_answer in parts if is_answer) == answer


@pytest.mark.parametrize(
    "reply",
    [
        STEPS,
        STEPS + "So the total is 346.",
        STEPS + "**Final Answer:**",  # cut off before the answer
        "Answer: first guess\n\nThat was wrong, so it is the other one.",
        "#### Overview\nA queue keeps the order of the messages.",
        "The final answer depends on the year.\nIn 1994 it was 1.",
        "3\n\nis the number of sides.",
        "",
    ],
)
def test_without_a_clear_answer_the_whole_reply_is_returned(reply):
    assert stated_answer(reply) == reply


def _split(request_text, reply, rng):
    splitter, parts, rest = AnswerSplitter(request_text), [], reply
    while rest:
        size = rng.randint(1, 12)
        parts += splitter.feed(rest[:size])
        rest = rest[size:]
    parts += splitter.close()
    assert "".join(text for text, _ in parts) == reply
    return "".join(text for text, is_answer in parts if is_answer)


TRIP = "A train leaves at 14:45 and arrives at 17:20. How long is the trip?"


@pytest.mark.parametrize(
    "request_text, closing, answer",
    [
        (TRIP, "**Conclusion:**\nIt takes 155 minutes.", "**Conclusion:**\nIt takes 155 minutes."),
        (TRIP, "### Final Conclusion\n\n**155**", "### Final Conclusion\n\n**155**"),
        ("What is 15% of 240?", "Conclusion: It is **36**.", "Conclusion: It is **36**."),
        (TRIP, "**Conclusion:**\n155 minutes.\n\nFinal Answer: 155", "Final Answer: 155"),
        (TRIP, "**Conclusion:**\n155 minutes.\n\n#### 155", "#### 155"),
        (TRIP, "**Conclusion:**\nIt depends on the train.", ""),
        (TRIP, "**Conclusion:**\n1. 2 hours\n2. 35 minutes", ""),
        (TRIP, "**Conclusion:**", ""),
        (TRIP, "The conclusion is 155 minutes.", ""),
        ("How do I boil an egg?", "**Conclusion:**\nBoil it for 7 minutes.", ""),
        ("Compare 2 databases.", "**Conclusion:**\nPostgres wins 2 to 1.", ""),
        ("Write a poem: how long is a day?", "**Conclusion:**\nA day has 24 hours.", ""),
    ],
)
def test_a_conclusion_is_the_answer_only_if_it_states_the_amount_asked_for(
    request_text, closing, answer
):
    rng = random.Random(closing)
    for _ in range(50):
        assert _split(request_text, STEPS + closing, rng) == answer


PARAGRAPHS = "Step 1: Logs grow.\n\nStep 2: Nobody deletes them.\n\nStep 3: The disk is full.\n\n"
CODE = "Step 1: Reverse it.\n\n```python\ndef check(s):\n    return s == s[::-1]\n```\n\n"
EXPLAIN = "Explain in three short paragraphs why log files fill up disks."


@pytest.mark.parametrize(
    "request_text, steps, closing, kept",
    [
        (EXPLAIN, PARAGRAPHS, "**Final Answer:**\nLogs grow until the disk is full.", False),
        (EXPLAIN, PARAGRAPHS, "Final Answer: See the three paragraphs above.", False),
        (EXPLAIN, PARAGRAPHS, "**Final Answer:**\n\nIt is ready.\n\nAnything else?", False),
        (EXPLAIN, PARAGRAPHS, "**Final Answer:**\n\nHi,\n\nlogs grow.\n\nBest,\nAna", True),
        ("Could you explain it?", PARAGRAPHS, "Final Answer: See above.", False),
        (EXPLAIN, "Step 1: Think.\n", "Final Answer: Logs grow until the disk is full.", True),
        ("Why do they fill up?", PARAGRAPHS, "Final Answer: Nobody deletes them.", True),
        ("Add 40 and 2.", PARAGRAPHS, "### Final Answer\n**42**", True),
        ("Pick an option.", PARAGRAPHS, "Answer: D", True),
        ("Can you write a check?", CODE, "Final Answer: The function works.\n\nIt is fast.", False),
        ("Write a check.", CODE, "### Final Answer\n\n```python\ncheck = is_same\n```", True),
        ("Write a check.", CODE, "Final Answer: Call it:\n```\ncheck(s)\n```", False),
        ("What does it print?", CODE, "Final Answer: 7", True),
    ],
)
def test_an_answer_that_only_sums_up_the_steps_is_not_taken_for_the_text(
    request_text, steps, closing, kept
):
    rng = random.Random(closing)
    for _ in range(50):
        splitter, parts, rest = AnswerSplitter(request_text), [], steps + closing
        while rest:
            size = rng.randint(1, 12)
            parts += splitter.feed(rest[:size])
            rest = rest[size:]
        parts += splitter.close()
        assert "".join(text for text, _ in parts) == steps + closing
        answer = "".join(text for text, is_answer in parts if is_answer)
        assert answer == splitter.answer == (closing if kept else "")


def _agent(name, **settings):
    agent = AGENT_MAP[name](model="m", **settings)
    numbers = iter(range(1000))

    def generate(*args, **kwargs):
        yield from (
            f"Step 1: Look.\nThis is reply {next(numbers)}.\n",
            "\nFinal Answer: it ",
            "is 7",
        )

    agent.client.generate = generate
    return agent


STREAMED = ["tot", "mcts", "socratic", "analogical", "debate", "decomposed", "least_to_most"]


@pytest.mark.parametrize(
    "name", ["cot", *STREAMED, "reflection", "refinement", "complex_refinement"]
)
def test_the_answer_comes_once_and_after_the_steps(name):
    small = {"mcts": {"max_simulations": 2}, "refinement": {"max_iterations": 1}}.get(name, {})
    parts = list(_agent(name, **small).stream_parts("Why?"))
    kinds = [kind for kind, _ in parts]
    assert "trace" in kinds and kinds == sorted(kinds, reverse=True)
    steps = "".join(text for kind, text in parts if kind == "trace")
    answer = "".join(text for kind, text in parts if kind == "answer")
    if name == "cot":
        assert answer == "Final Answer: it is 7" and "This is reply 0." in steps
        assert "Final Answer" not in steps
    elif name in STREAMED:
        assert answer.startswith("Step 1") and answer.splitlines()[1] not in steps

    result = _agent(name, **small).solve("Why?")
    assert result.answer.endswith("Final Answer: it is 7")
    assert result.trace.startswith(result.steps.rstrip("\n"))
    assert len(result.steps) + len(result.answer) == len(result.trace)


def test_auto_returns_the_answer_and_not_the_whole_check_again():
    result = _agent("auto").solve("How many?")
    assert result.answer == "Final Answer: it is 7"
    assert "[Direct answer confirmed]" in result.steps

"""The contract every registered strategy must meet. Adding one to AGENT_MAP enrols it here."""

import json
from pathlib import Path

import pytest

from agent_reasoning.agents import AGENT_MAP, ReasoningResult
from agent_reasoning.agents.meta import MetaReasoningAgent
from agent_reasoning.agents.parsing import asks_for_text, is_value
from agent_reasoning.client import OllamaClient, OllamaError

QUESTION = "QUESTION-MARKER: how many apples are left?"
# Parsable by every strategy: a two-item plan, a low score, a verdict and an answer.
REPLY = "1. first step\n2. second step\nSCORE: 0.2\nFinal Answer: 42"

STRATEGIES = sorted({cls: name for name, cls in AGENT_MAP.items()}.values())


@pytest.fixture
def model(monkeypatch):
    """Replace the transport with a scripted model that records every prompt."""

    class Model:
        prompts = []
        reply = staticmethod(lambda prompt: REPLY)

    recorder = Model()
    recorder.prompts = []

    def generate(self, prompt, system=None, **kwargs):
        self.calls += 1
        recorder.prompts.append(prompt)
        yield recorder.reply(prompt)

    monkeypatch.setattr(OllamaClient, "generate", generate)
    return recorder


@pytest.mark.parametrize("name", STRATEGIES)
def test_exactly_one_final_answer_and_it_comes_last(name, model):
    events = list(AGENT_MAP[name](model="m").stream_structured(QUESTION))
    assert [e.event_type for e in events].count("final") == 1
    assert events[-1].event_type == "final"
    assert "42" in events[-1].data


@pytest.mark.parametrize("name", STRATEGIES)
def test_the_answering_call_sees_the_question(name, model):
    AGENT_MAP[name](model="m").solve(QUESTION)
    assert QUESTION in model.prompts[-1]


@pytest.mark.parametrize("name", STRATEGIES)
def test_answer_is_separate_from_trace(name, model):
    agent = AGENT_MAP[name](model="m")
    result = agent.solve(QUESTION)
    assert isinstance(result, ReasoningResult)
    assert result.calls == len(model.prompts)
    parts = list(agent.stream_parts(QUESTION))
    assert "".join(text for kind, text in parts if kind == "answer") == result.answer


@pytest.mark.parametrize("max_calls", [1, 2, 3, 5])
@pytest.mark.parametrize("name", STRATEGIES)
def test_call_budget_is_a_hard_limit_and_still_yields_an_answer(name, max_calls, model):
    result = AGENT_MAP[name](model="m", max_calls=max_calls).solve(QUESTION)
    assert 1 <= len(model.prompts) <= max_calls
    assert result.answer


@pytest.mark.parametrize("name", STRATEGIES)
def test_an_outage_raises_instead_of_becoming_an_answer(name):
    agent = AGENT_MAP[name](model="m", base_url="http://127.0.0.1:1")
    with pytest.raises(OllamaError):
        agent.solve(QUESTION)


@pytest.mark.parametrize("category", sorted(MetaReasoningAgent.ROUTING_TABLE))
def test_meta_can_delegate_every_category(category, model):
    model.reply = lambda p: f"CATEGORY: {category}" if p.startswith("Classify") else REPLY
    assert "42" in AGENT_MAP["meta"](model="m").solve(QUESTION).answer


def test_recursive_counts_sub_calls_against_the_budget(model):
    code = "```python\nfor i in range(9):\n    sub_llm('x')\nFINAL_ANSWER = 'done'\n```"
    model.reply = lambda p: code
    agent = AGENT_MAP["recursive"](model="m", max_calls=4)
    result = agent.solve(QUESTION)
    assert "call budget of 4 reached" in result.trace
    assert result.calls == 4


@pytest.mark.parametrize(
    "replies, winner",
    [
        (["42", "42.", "**42**", "7", "7"], "42"),  # formatting does not split a vote
        ([None, None, None, "42", "42"], "42"),  # unparsed samples abstain
    ],
)
def test_consistency_votes_on_content(replies, winner, model):
    queue = iter(replies)

    def reply(_prompt):
        answer = next(queue)
        return "I am not sure" if answer is None else f"Final Answer: {answer}"

    model.reply = reply
    agent = AGENT_MAP["consistency"](model="m", samples=len(replies))
    assert agent.solve(QUESTION).answer == winner


def _auto(model, replies, **kwargs):
    queue = iter(replies)
    model.reply = lambda prompt: next(queue)
    return AGENT_MAP["auto"](model="m", **kwargs).solve(QUESTION)


@pytest.mark.parametrize(
    "answers, winner, calls",
    [
        (["42", "42"], "42", 2),  # confirmed
        (["$42.00", "**42.**"], "42.", 2),  # confirmed despite formatting
        (["B", "(B) mitosis"], "mitosis", 2),
        (["10 am", "10 pm", "10 pm"], "10 pm", 3),  # units matter
        (["2 hours and 35 minutes", "2 hours 35 minutes"], "2 hours 35 minutes", 2),
        (["2 cats 3 dogs", "2 cats and 3 dogs", "2 cats and 3 dogs"], "2 cats and 3 dogs", 3),
        (["7", "42", "42"], "42", 3),  # settled two to nil
        (["7", "42", "7", "42", "42"], "42", 5),  # 3-1 settles, 2-1 does not
        (["1", "2", "3", "3", "4"], "3", 5),  # limit reached: most frequent wins
    ],
)
def test_auto_votes_only_while_unsure(answers, winner, calls, model):
    replies = [f"Because.\nFinal Answer: {a}" for a in answers]
    result = _auto(model, replies, max_samples=4)
    assert result.answer.rstrip("*").endswith(winner)
    assert result.calls == calls


def test_auto_does_not_vote_on_open_ended_requests(model):
    result = _auto(model, ["Roses are red\nViolets are blue", "A better poem\nwith two lines"])
    assert result.answer == "A better poem\nwith two lines"
    assert result.calls == 2


def test_auto_survives_a_missing_answer_line(model):
    result = _auto(model, ["Final Answer: 7", "I ran out of\nroom", *["So:\nFinal Answer: 42"] * 2])
    assert result.answer.endswith("42") and result.calls == 4


EMAIL = "Subject: Meeting moved\n\nHi all,\nFriday's meeting is now on Monday.\n\nBest,\nAna"
POINTERS = [
    "See the email draft above.",
    "Moved to Monday",
    "The email moves the meeting from Friday to Monday and apologises for the short notice given.",
]


@pytest.mark.parametrize("direct", [EMAIL, *(f"{EMAIL}\n\nFinal Answer: {p}" for p in POINTERS)])
@pytest.mark.parametrize("pointer", POINTERS)
def test_auto_returns_the_whole_text_it_was_asked_for(direct, pointer, model):
    check = f"Step 1: Draft it.\n\n{EMAIL}\n\n**Final Answer:** {pointer}"
    result = _auto(model, [direct, check])
    assert EMAIL in result.answer
    assert result.calls == 2


def test_auto_keeps_voting_on_names_after_a_long_direct_reply(model):
    replies = ["It is a long story.\nIt began in 1900.\nFinal Answer: Niels Bohr"]
    result = _auto(model, replies + ["So:\nFinal Answer: Max Planck"] * 2)
    assert result.answer == "So:\nFinal Answer: Max Planck"
    assert result.calls == 3


def test_auto_returns_only_the_answer_to_a_short_question(model):
    direct = "It was written by F. Scott Fitzgerald.\n\nFinal Answer: F. Scott Fitzgerald"
    check = "Step 1: Recall it.\n\nFinal Answer: F. Scott Fitzgerald"
    assert _auto(model, [direct, check]).answer == "Final Answer: F. Scott Fitzgerald"


def test_auto_does_not_take_the_first_line_of_a_program_for_an_answer(model):
    program = "```python\ndef check(s):\n    return s == s[::-1]\n```"
    result = _auto(model, [f"Here it is.\n{program}", f"Step 1.\n\nFinal Answer:\n{program}"])
    assert program in result.answer
    assert result.calls == 2

    direct = f"{program}\n\nFinal Answer: check(s)"
    check = f"Step 1.\n\n{program}\n\nFinal Answer: The function above."
    result = _auto(model, [direct, check])
    assert program in result.answer
    assert result.calls == 2


def test_auto_returns_the_list_when_its_last_line_only_counts_it(model):
    """A real run: the direct reply was a list of five that ended in "Final Answer: 5"."""
    run = json.loads((Path(__file__).parent / "recorded" / "auto-list.json").read_text())
    replies = iter(run["replies"])
    model.reply = lambda prompt: next(replies)
    result = AGENT_MAP["auto"](model="m").solve(run["prompt"])
    assert result.answer == run["replies"][1]
    assert result.calls == 2


@pytest.mark.parametrize("name, calls", [("history", 4), ("update", 2)])
def test_auto_returns_the_whole_reply_when_nothing_can_be_voted_on(name, calls, model):
    """Real runs of everyday requests that each used to return one closing sentence."""
    run = json.loads((Path(__file__).parent / "recorded" / f"auto-{name}.json").read_text())
    replies = iter(run["replies"])
    model.reply = lambda prompt: next(replies)
    result = AGENT_MAP["auto"](model="m", max_samples=3).solve(run["prompt"])
    assert result.answer == run["replies"][1]
    assert result.calls == calls


@pytest.mark.parametrize(
    "direct, check",
    [
        (
            "Tests pass, launch on 12 May.",
            "Tests pass, launch on 12 May.",
        ),  # agreed, yet a sentence
        ("7", "42"),  # two values that never agree
    ],
)
def test_auto_keeps_the_steps_unless_replies_agree_on_a_value_or_name(direct, check, model):
    reply = f"Step 1: Work it out.\n\nFinal Answer: {check}"
    result = _auto(model, [f"Final Answer: {direct}", reply], max_samples=1)
    assert result.answer == reply


@pytest.mark.parametrize(
    "index, closing",
    [(0, "Final Conclusion"), (1, "Final Conclusion"), (2, "Conclusion"), (3, "Conclusion")],
)
def test_cot_does_not_repeat_the_steps_when_a_conclusion_states_the_answer(index, closing, model):
    """Real runs. The first one got the sum wrong, which is not what is tested here."""
    run = json.loads((Path(__file__).parent / "recorded" / "cot-conclusions.json").read_text())
    reply = run["replies"][index]
    model.reply = lambda prompt: reply
    result = AGENT_MAP["cot"](model="m").solve(run["prompt"])
    assert result.answer.startswith(f"**{closing}:**\nThe ")
    assert reply.endswith(result.answer) and result.answer.count("\n") == 1
    assert result.answer not in result.steps


@pytest.mark.parametrize("name", ["auto", "cot", "consistency", "react"])
def test_a_list_is_not_replaced_by_its_length(name, model):
    items = "1. Check the tests.\n2. Check the logs.\n3. Check the backups."
    model.reply = lambda prompt: f"{items}\n\nFinal Answer: 3"
    agent = AGENT_MAP[name](model="m")
    assert items in agent.solve("List three things to check.").answer
    assert items not in agent.solve("How many things are there to check?").answer


@pytest.mark.parametrize(
    "request_text, expected",
    [
        ("List five things to check before a deployment, one line each.", True),
        ("Write a short email that moves Friday's meeting to Monday.", True),
        ("Could you please write a Python function that reverses a string?", True),
        ("Our server is down. Draft a note to the customers.", True),
        ("Give me three names for a coffee shop.", True),
        ("Write 3/4 as a decimal.", False),
        ("Give me the capital of France.", False),
        ("What is the list price of 12 pens?", False),
        ("Who wrote the email?", False),
    ],
)
def test_requests_for_a_text_are_told_from_questions(request_text, expected):
    assert asks_for_text(request_text) is expected


def test_cot_returns_the_whole_text_it_was_asked_for(model):
    model.reply = lambda prompt: f"Step 1: Draft it.\n\n{EMAIL}\n\nFinal Answer: {POINTERS[0]}"
    result = AGENT_MAP["cot"](model="m").solve("Write an email that moves the meeting.")
    assert EMAIL in result.answer


def test_react_returns_the_program_from_an_earlier_step(model):
    program = "```python\ndef check(s):\n    return s == s[::-1]\n```"
    replies = iter([f"Here is the code:\n\n{program}", "Final Answer: The function works."])
    model.reply = lambda prompt: next(replies)
    assert program in AGENT_MAP["react"](model="m").solve("Write a check.").answer

    replies = iter([f"Here is the code:\n\n{program}", *["It works.\n\nAsk for more."] * 2])
    answer = AGENT_MAP["react"](model="m", max_steps=3).solve("Write a check.").answer
    assert program in answer and answer.count("It works.") == 1


@pytest.mark.parametrize("pointers", [POINTERS, POINTERS[:1] * 3, [""] * 3, ["```python"] * 3])
def test_consistency_returns_the_whole_text_it_was_asked_for(pointers, model):
    replies = iter([f"{EMAIL}\n\nFinal Answer: {p}" for p in pointers])
    model.reply = lambda prompt: next(replies)
    assert EMAIL in AGENT_MAP["consistency"](model="m", samples=3).solve(QUESTION).answer

    program = "```python\ndef check(s):\n    return s == s[::-1]\n```"
    model.reply = lambda prompt: f"{program}\n\nFinal Answer: check(s)"
    assert program in AGENT_MAP["consistency"](model="m", samples=3).solve(QUESTION).answer


def test_consistency_returns_a_name_most_paths_agree_on(model):
    model.reply = lambda prompt: "Step 1: Recall it.\n\nFinal Answer: F. Scott Fitzgerald"
    agent = AGENT_MAP["consistency"](model="m", samples=3)
    assert agent.solve(QUESTION).answer == "F. Scott Fitzgerald"


@pytest.mark.parametrize(
    "answer, expected",
    [
        ("42", True),
        ("$1,200.50", True),
        ("2 hours 35 minutes", True),
        ("(B) mitosis", True),
        ("it is 7", True),
        ("F. Scott Fitzgerald", False),
        ("See the email draft above.", False),
        ("Moved to Monday at 10", False),
        ("", False),
    ],
)
def test_a_value_says_everything_by_itself(answer, expected):
    assert is_value(answer) is expected


@pytest.mark.parametrize("template", ["deep_analysis", "robust_answer", "creative_exploration"])
def test_circuits_run_every_step_and_keep_the_question(template, model):
    from agent_reasoning.circuits import ReasoningCircuit

    seen = [0]
    circuit = ReasoningCircuit.from_template(template, model="m")
    for event in circuit.stream_structured(QUESTION):
        if event.event_type == "circuit_node" and event.is_update:
            step = model.prompts[seen[-1] :]
            assert step and any(QUESTION in p for p in step)
            seen.append(len(model.prompts))
    assert len(seen) == len(circuit.steps) + 1


def test_chain_passes_answers_not_traces(model):
    from agent_reasoning.chain import AgentChain

    AgentChain(["tot", "standard"], model="m").run(QUESTION)
    assert "Final Answer: 42" in model.prompts[-1]
    assert "Exploring branches" not in model.prompts[-1]

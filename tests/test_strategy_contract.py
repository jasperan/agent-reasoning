"""The contract every registered strategy must meet. Adding one to AGENT_MAP enrols it here."""

import pytest

from agent_reasoning.agents import AGENT_MAP, ReasoningResult
from agent_reasoning.agents.meta import MetaReasoningAgent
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

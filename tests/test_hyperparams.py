import inspect
from unittest.mock import patch

import pytest

from agent_reasoning.agent_metadata import AGENT_METADATA
from agent_reasoning.agents import AGENT_MAP


def test_base_agent_accepts_kwargs():
    """BaseAgent should accept arbitrary kwargs without crashing."""
    with patch("agent_reasoning.client.OllamaClient"):
        from agent_reasoning.agents.base import BaseAgent

        sig = inspect.signature(BaseAgent.__init__)
        assert any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()), (
            "BaseAgent.__init__ should accept **kwargs"
        )


def test_agent_with_unknown_params_doesnt_crash():
    """Passing unknown params to an agent should not raise TypeError."""
    with patch("agent_reasoning.client.OllamaClient"):
        from agent_reasoning.agents.cot import CoTAgent

        try:
            CoTAgent(model="test", unknown_param=42, another_param="hello")
        except TypeError:
            pytest.fail("Agent should accept unknown kwargs via BaseAgent.__init__ **kwargs")


@pytest.mark.parametrize(
    ("agent_id", "param", "default", "value"),
    [
        (agent_id, param, schema["default"], schema["max"])
        for agent_id, meta in AGENT_METADATA.items()
        for param, schema in meta["parameters"].items()
    ],
)
def test_advertised_parameters_take_effect(agent_id, param, default, value):
    """Every tunable shown to users must reach the agent, with the documented default."""
    agent_class = AGENT_MAP[agent_id]
    assert getattr(agent_class(model="test"), param) == default
    assert getattr(agent_class(model="test", **{param: value}), param) == value


def test_standard_agent_accepts_unknown_params():
    """StandardAgent should silently absorb unknown kwargs."""
    with patch("agent_reasoning.client.OllamaClient"):
        from agent_reasoning.agents.standard import StandardAgent

        try:
            StandardAgent(model="test", some_future_param=True)
        except TypeError:
            pytest.fail(
                "StandardAgent should accept unknown kwargs via BaseAgent.__init__ **kwargs"
            )

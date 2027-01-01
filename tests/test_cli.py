"""The interactive CLI: what its menu offers and what a run leaves on screen."""

import io
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from agent_reasoning.agent_metadata import AGENT_METADATA, PRIMARY_AGENT_IDS
from agent_reasoning.visualization import get_visualizer
from agent_reasoning.visualization.base import plain_math
from agent_reasoning.visualization.models import ChainStep, StreamEvent

sys.path.insert(0, str(Path(__file__).parents[1]))  # agent_cli.py is a script, not a package

import agent_cli  # noqa: E402


@pytest.fixture
def screen(monkeypatch):
    output = io.StringIO()
    monkeypatch.setattr(agent_cli.console, "file", output)
    monkeypatch.setattr(agent_cli, "clear_screen", lambda: None)
    return output


def fake_agent(monkeypatch, strategy, events):
    class Agent:
        def __init__(self, model):
            pass

        def stream_structured(self, query):
            yield from events

    monkeypatch.setitem(agent_cli.AGENT_MAP, strategy, Agent)


def test_menu_offers_every_strategy(monkeypatch, screen):
    offered = []

    def select(message, choices, **kwargs):
        offered.extend(getattr(choice, "value", None) for choice in choices)
        return SimpleNamespace(ask=lambda: "0")

    monkeypatch.setattr(agent_cli.questionary, "select", select)
    with pytest.raises(SystemExit):
        agent_cli.main_menu()
    assert set(PRIMARY_AGENT_IDS) <= set(offered)


def test_model_menu_offers_muse_glimmer_while_its_server_runs(monkeypatch, screen):
    offered = []

    def select(message, choices, **kwargs):
        offered.append(choices)
        return SimpleNamespace(ask=lambda: None)

    monkeypatch.setattr(agent_cli.questionary, "select", select)
    monkeypatch.setattr(agent_cli, "get_ollama_models", lambda: ["qwen3.5:4b"])
    for running in (True, False):
        monkeypatch.setattr(agent_cli, "muse_is_running", lambda: running)
        agent_cli.select_model_panel()
    assert offered == [["qwen3.5:4b", "muse-glimmer"], ["qwen3.5:4b"]]


def test_no_placeholder_references():
    references = [ref for _, _, ref, _ in agent_cli.AGENT_DESCRIPTIONS.values()]
    references += [meta["reference"] for meta in AGENT_METADATA.values()]
    assert not [ref for ref in references if "Author" in ref]


def test_long_step_is_shown_to_the_end(monkeypatch, screen):
    content = "### Step 1: Work it out\n" + "word " * 200 + "\nThe ball costs $0.05."
    fake_agent(monkeypatch, "cot", [StreamEvent("chain_step", ChainStep(step=1, content=content))])
    agent_cli.run_with_visualizer("cot", "q", get_visualizer("cot"))
    shown = screen.getvalue()
    assert "Work it out" in shown and "###" not in shown
    assert "The ball costs $0.05." in shown


@pytest.mark.parametrize("strategy", ["tot", "react", "debate", "consistency", "least_to_most"])
def test_answer_is_shown_in_full(monkeypatch, screen, strategy):
    answer = "word " * 200 + "\n\nThe ball costs five cents."
    fake_agent(monkeypatch, strategy, [StreamEvent("final", answer)])
    agent_cli.run_with_visualizer(strategy, "q", get_visualizer(strategy))
    assert screen.getvalue().count("The ball costs five cents.") == 1


@pytest.mark.parametrize(
    "latex, text",
    [
        (r"Let $B$ be the ball", "Let B be the ball"),
        (r"$$\frac{0.10}{2} = \$0.05$$", "0.10/2 = $0.05"),
        (r"Subtract $1.00$ from both sides", "Subtract 1.00 from both sides"),
        ("It costs $1.10 in total and $1.00 more", "It costs $1.10 in total and $1.00 more"),
    ],
)
def test_plain_math(latex, text):
    assert plain_math(latex) == text


def test_gateway_without_its_extra_says_what_to_install():
    code = "import sys; sys.modules['fastapi'] = None; import agent_reasoning.server"
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.returncode == 1
    assert 'pip install "agent-reasoning[server]"' in result.stderr
    assert "Traceback" not in result.stderr

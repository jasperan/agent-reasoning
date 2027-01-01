"""A strategy has one name, whichever screen or page shows it."""

import re
from pathlib import Path

from agent_reasoning.agent_metadata import AGENT_METADATA

ROOT = Path(__file__).parent.parent
NAMES = {id: about["name"] for id, about in AGENT_METADATA.items()}


def test_python_menu():
    import agent_cli

    assert {id: about[0] for id, about in agent_cli.AGENT_DESCRIPTIONS.items()} == NAMES


def test_terminal_ui():
    source = (ROOT / "tui/internal/ui/sidebar.go").read_text()
    names = source.partition("defaultNames = ")[2].partition("\n}\n")[0]
    assert dict(re.findall(r'"([a-z_]+)": "([^"]+)"', names)) == NAMES


def test_project_page():
    source = (ROOT / "interactive/explorer/strategies.ts").read_text()
    assert dict(re.findall(r'id: "([a-z_]+)",\s*name: "([^"]+)"', source)) == NAMES

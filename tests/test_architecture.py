"""Structural invariants of the agent registry, config loading and server bind defaults."""

import ast
import importlib
import inspect
import pkgutil
from pathlib import Path

import agent_reasoning.agents as agents_pkg
from agent_reasoning import config
from agent_reasoning.agents import AGENT_MAP
from agent_reasoning.agents.base import BaseAgent

REPO_ROOT = Path(__file__).resolve().parent.parent


def _agent_classes_in_package():
    found = set()
    for info in pkgutil.iter_modules(agents_pkg.__path__):
        module = importlib.import_module(f"agent_reasoning.agents.{info.name}")
        for _, cls in inspect.getmembers(module, inspect.isclass):
            if (
                issubclass(cls, BaseAgent)
                and cls is not BaseAgent
                and cls.__module__ == module.__name__
            ):
                found.add(cls)
    return found


def test_every_agent_class_is_registered():
    unregistered = {c.__name__ for c in _agent_classes_in_package()} - {
        c.__name__ for c in AGENT_MAP.values()
    }
    assert not unregistered, f"BaseAgent subclasses missing from AGENT_MAP: {unregistered}"


def test_strategy_keys_are_parseable_from_model_names():
    # The interceptor splits "model+strategy" on the first "+" and lower-cases/strips the tag.
    for key in AGENT_MAP:
        assert key == key.lower().strip() and "+" not in key, f"unroutable strategy key {key!r}"


def test_load_config_never_creates_the_config_file(tmp_path, monkeypatch):
    target = tmp_path / "config.yaml"
    monkeypatch.setattr(config, "CONFIG_FILE", target)
    assert config.load_config() == config.DEFAULT_CONFIG
    assert config.get_ollama_host() == config.DEFAULT_CONFIG["ollama"]["host"]
    assert not target.exists()


def test_server_never_defaults_to_binding_every_interface():
    # The gateway is unauthenticated and the "recursive" strategy executes LLM-written code.
    path = REPO_ROOT / "src/agent_reasoning/server.py"
    constants = {
        n.value for n in ast.walk(ast.parse(path.read_text())) if isinstance(n, ast.Constant)
    }
    assert "0.0.0.0" not in constants
    assert "127.0.0.1" in constants, "the server no longer names the loopback default"

"""Structural invariants of the agent registry, config loading and server bind defaults."""

import ast
import importlib
import inspect
import pkgutil
from pathlib import Path

import agent_reasoning.agents as agents_pkg
from agent_reasoning import config
from agent_reasoning.agents.base import BaseAgent
from agent_reasoning.interceptor import AGENT_MAP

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


def test_every_agent_class_is_registered_in_interceptor_map():
    unregistered = {c.__name__ for c in _agent_classes_in_package()} - {
        c.__name__ for c in AGENT_MAP.values()
    }
    assert not unregistered, (
        f"BaseAgent subclasses missing from interceptor.AGENT_MAP: {unregistered}"
    )


def test_registered_agents_override_stream():
    # BaseAgent.stream() and BaseAgent.run() call each other, so a subclass that
    # overrides neither recurses forever.
    for key, cls in AGENT_MAP.items():
        assert issubclass(cls, BaseAgent), f"{key} -> {cls} is not a BaseAgent"
        assert "stream" in vars(cls), f"{cls.__name__} (strategy '{key}') must implement stream()"


def test_strategy_keys_are_parseable_from_model_names():
    # The interceptor splits "model+strategy" on the first "+" and lower-cases/strips the tag.
    for key in AGENT_MAP:
        assert key == key.lower().strip() and "+" not in key, f"unroutable strategy key {key!r}"


def test_agents_package_map_agrees_with_interceptor_map():
    # agents.AGENT_MAP is the registry used by MetaReasoningAgent and circuits.
    for key, cls in agents_pkg.AGENT_MAP.items():
        assert AGENT_MAP.get(key) is cls, f"'{key}' differs between the two AGENT_MAPs"


def test_load_config_never_creates_the_config_file(tmp_path, monkeypatch):
    target = tmp_path / "config.yaml"
    monkeypatch.setattr(config, "CONFIG_FILE", target)
    assert config.load_config() == config.DEFAULT_CONFIG
    assert config.get_ollama_host() == config.DEFAULT_CONFIG["ollama"]["host"]
    assert not target.exists()


def test_servers_never_default_to_binding_every_interface():
    # The gateway is unauthenticated and the "recursive" strategy executes LLM-written code.
    for path in (REPO_ROOT / "server.py", REPO_ROOT / "src/agent_reasoning/server.py"):
        constants = {
            n.value for n in ast.walk(ast.parse(path.read_text())) if isinstance(n, ast.Constant)
        }
        assert "0.0.0.0" not in constants, path
        assert "127.0.0.1" in constants, f"{path} no longer names the loopback default"

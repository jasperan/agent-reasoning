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


def test_unreadable_config_is_reported_once(tmp_path, monkeypatch, capsys):
    for name, text in {"a.yaml": "ollama: [oops", "b.yaml": "just text", "c.yaml": "- 1"}.items():
        target = tmp_path / name
        target.write_text(text)
        monkeypatch.setattr(config, "CONFIG_FILE", target)
        assert config.load_config() == config.load_config() == config.DEFAULT_CONFIG
        said = capsys.readouterr().err
        assert said.startswith(f"Ignoring {target}, which cannot be read: ")
        assert said.count("\n") == 1


def test_load_config_never_creates_the_config_file(tmp_path, monkeypatch):
    target = tmp_path / "config.yaml"
    monkeypatch.setattr(config, "CONFIG_FILE", target)
    monkeypatch.setattr(config, "_OLD_CONFIG_FILE", target)
    assert config.load_config() == config.DEFAULT_CONFIG
    assert config.get_ollama_host() == config.DEFAULT_CONFIG["ollama"]["host"]
    assert not target.exists()


def test_settings_stay_in_a_clone_and_out_of_site_packages(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "home"))
    monkeypatch.delenv("AGENT_REASONING_OLLAMA_HOST", raising=False)
    assert config._locate(REPO_ROOT) == (REPO_ROOT / "config.yaml",) * 2

    installed = tmp_path / "venv/lib/python3.12"
    installed.mkdir(parents=True)
    old = installed / "config.yaml"
    old.write_text("ollama:\n  host: http://saved-by-1.2.0:11434\n")
    new, fallback = config._locate(installed)
    monkeypatch.setattr(config, "CONFIG_FILE", new)
    monkeypatch.setattr(config, "_OLD_CONFIG_FILE", fallback)
    assert config.get_ollama_host() == "http://saved-by-1.2.0:11434"

    config.set_ollama_host("http://10.0.0.7:11434")
    assert config.get_ollama_host() == "http://10.0.0.7:11434"
    assert new.is_relative_to(tmp_path / "home")
    assert "saved-by-1.2.0" in old.read_text()


def test_saving_the_same_address_keeps_the_comments(tmp_path, monkeypatch):
    target = tmp_path / "config.yaml"
    text = "# my server\nollama:\n  host: http://10.0.0.7:11434\n"
    target.write_text(text)
    monkeypatch.setattr(config, "CONFIG_FILE", target)
    config.set_ollama_host("http://10.0.0.7:11434")
    assert target.read_text() == text


def test_environment_overrides_the_saved_address_without_saving(tmp_path, monkeypatch):
    target = tmp_path / "config.yaml"
    monkeypatch.setattr(config, "CONFIG_FILE", target)
    monkeypatch.setenv("AGENT_REASONING_OLLAMA_HOST", "http://10.0.0.7:11434")
    assert config.get_ollama_host() == "http://10.0.0.7:11434"
    assert not target.exists()


def test_server_never_defaults_to_binding_every_interface():
    # The gateway is unauthenticated and the "recursive" strategy executes LLM-written code.
    path = REPO_ROOT / "src/agent_reasoning/server.py"
    constants = {
        n.value for n in ast.walk(ast.parse(path.read_text())) if isinstance(n, ast.Constant)
    }
    assert "0.0.0.0" not in constants
    assert "127.0.0.1" in constants, "the server no longer names the loopback default"

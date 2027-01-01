"""
Agent Reasoning: add a reasoning strategy to any Ollama model by changing its name.

Usage:
    from agent_reasoning import ReasoningInterceptor
    from agent_reasoning.agents import CoTAgent, ToTAgent, DebateAgent
    from agent_reasoning.ensemble import ReasoningEnsemble
    from agent_reasoning.circuits import ReasoningCircuit, CIRCUIT_TEMPLATES
    from agent_reasoning.config import get_ollama_host, set_ollama_host
"""

import importlib

# Public names are resolved on first access so importing the package (or a
# light submodule like ``agent_reasoning.agent_metadata``) does not pull in
# every agent, the visualizers/rich, requests or yaml.
_EXPORTS = {
    "AnalogicalAgent": ("agent_reasoning.agents", "AnalogicalAgent"),
    "DebateAgent": ("agent_reasoning.agents", "DebateAgent"),
    "MCTSAgent": ("agent_reasoning.agents", "MCTSAgent"),
    "MetaReasoningAgent": ("agent_reasoning.agents", "MetaReasoningAgent"),
    "SocraticAgent": ("agent_reasoning.agents", "SocraticAgent"),
    "CIRCUIT_TEMPLATES": ("agent_reasoning.circuits", "CIRCUIT_TEMPLATES"),
    "ReasoningCircuit": ("agent_reasoning.circuits", "ReasoningCircuit"),
    "OllamaClient": ("agent_reasoning.client", "OllamaClient"),
    "get_ollama_host": ("agent_reasoning.config", "get_ollama_host"),
    "load_config": ("agent_reasoning.config", "load_config"),
    "save_config": ("agent_reasoning.config", "save_config"),
    "set_ollama_host": ("agent_reasoning.config", "set_ollama_host"),
    "ReasoningEnsemble": ("agent_reasoning.ensemble", "ReasoningEnsemble"),
    "AGENT_MAP": ("agent_reasoning.interceptor", "AGENT_MAP"),
    "ReasoningInterceptor": ("agent_reasoning.interceptor", "ReasoningInterceptor"),
}


def __getattr__(name):
    if name in _EXPORTS:
        module_name, attr = _EXPORTS[name]
        value = getattr(importlib.import_module(module_name), attr)
        globals()[name] = value
        return value
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__version__ = "1.3.1"
__all__ = [
    "ReasoningInterceptor",
    "ReasoningEnsemble",
    "ReasoningCircuit",
    "CIRCUIT_TEMPLATES",
    "OllamaClient",
    "AGENT_MAP",
    "DebateAgent",
    "MCTSAgent",
    "AnalogicalAgent",
    "SocraticAgent",
    "MetaReasoningAgent",
    "get_ollama_host",
    "set_ollama_host",
    "load_config",
    "save_config",
]

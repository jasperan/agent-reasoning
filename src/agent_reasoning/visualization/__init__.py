"""Visualization models and components for reasoning agents.

The visualizer classes (and rich, which they import) are resolved on first
access so importing ``agent_reasoning.visualization.models`` from agent modules
does not drag rich and every visualizer into every process.
"""

import importlib

from agent_reasoning.visualization.models import (
    ChainStep,
    PipelineIteration,
    ReActStep,
    RefinementIteration,
    ReflectionIteration,
    StreamEvent,
    SubTask,
    TaskStatus,
    TreeNode,
    VotingSample,
)

_EXPORTS = {
    "AnalogyVisualizer": ("analogy_viz", "AnalogyVisualizer"),
    "BaseVisualizer": ("base", "BaseVisualizer"),
    "DebateVisualizer": ("debate_viz", "DebateVisualizer"),
    "DiffVisualizer": ("diff_viz", "DiffVisualizer"),
    "SocraticVisualizer": ("socratic_viz", "SocraticVisualizer"),
    "StepVisualizer": ("step_viz", "StepVisualizer"),
    "SwimlaneVisualizer": ("swimlane_viz", "SwimlaneVisualizer"),
    "TaskVisualizer": ("task_viz", "TaskVisualizer"),
    "TreeVisualizer": ("tree_viz", "TreeVisualizer"),
    "VotingVisualizer": ("voting_viz", "VotingVisualizer"),
}

_VISUALIZER_SPEC = {
    "tot": "TreeVisualizer",
    "tree_of_thoughts": "TreeVisualizer",
    "decomposed": "TaskVisualizer",
    "least_to_most": "TaskVisualizer",
    "ltm": "TaskVisualizer",
    # recursive/rlm uses text mode - no structured streaming
    "consistency": "VotingVisualizer",
    "self_consistency": "VotingVisualizer",
    "reflection": "DiffVisualizer",
    "self_reflection": "DiffVisualizer",
    "refinement": "DiffVisualizer",
    "refinement_loop": "DiffVisualizer",
    "iterative_refinement": "DiffVisualizer",
    "complex_refinement": None,  # Uses text mode with rich formatting
    "pipeline": None,
    "react": "SwimlaneVisualizer",
    "cot": "StepVisualizer",
    "chain_of_thought": "StepVisualizer",
    "debate": "DebateVisualizer",
    "adversarial": "DebateVisualizer",
    "adversarial_debate": "DebateVisualizer",
    "analogy": "AnalogyVisualizer",
    "analogical": "AnalogyVisualizer",
    "analogical_reasoning": "AnalogyVisualizer",
    "socratic": "SocraticVisualizer",
    "questioning": "SocraticVisualizer",
    "socratic_method": "SocraticVisualizer",
    # MCTS reuses TreeVisualizer
    "mcts": "TreeVisualizer",
    "monte_carlo": "TreeVisualizer",
    "standard": None,
    "auto": None,
}


def _load(name):
    module_name, attr = _EXPORTS[name]
    module = importlib.import_module(f"agent_reasoning.visualization.{module_name}")
    value = getattr(module, attr)
    globals()[name] = value
    return value


def __getattr__(name):
    if name in _EXPORTS:
        return _load(name)
    if name == "VISUALIZER_MAP":
        mapping = {
            strategy: _load(cls) if cls else None for strategy, cls in _VISUALIZER_SPEC.items()
        }
        globals()[name] = mapping
        return mapping
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def get_visualizer(strategy: str, **kwargs):
    """Get the appropriate visualizer for a strategy."""
    viz_name = _VISUALIZER_SPEC.get(strategy.lower())
    if viz_name:
        return _load(viz_name)(**kwargs)
    return None


__all__ = [
    "TaskStatus",
    "TreeNode",
    "SubTask",
    "VotingSample",
    "ReflectionIteration",
    "RefinementIteration",
    "PipelineIteration",
    "ReActStep",
    "ChainStep",
    "StreamEvent",
    "BaseVisualizer",
    "TreeVisualizer",
    "TaskVisualizer",
    "VotingVisualizer",
    "DiffVisualizer",
    "SwimlaneVisualizer",
    "StepVisualizer",
    "DebateVisualizer",
    "AnalogyVisualizer",
    "SocraticVisualizer",
    "VISUALIZER_MAP",
    "get_visualizer",
]

# src/visualization/swimlane_viz.py
from collections import Counter
from typing import Dict

from rich.console import Group, RenderableType
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .base import BaseVisualizer, prose
from .models import ReActStep, StreamEvent, TaskStatus


class SwimlaneVisualizer(BaseVisualizer):
    """Visualizer for ReAct - three-track thought/action/observation."""

    def __init__(self, query: str = "", max_steps: int = 5, **kwargs):
        super().__init__(**kwargs)
        self.query = query
        self.max_steps = max_steps
        self.steps: Dict[int, ReActStep] = {}
        self.final_answer: str = ""
        self.tool_usage: Dict[str, int] = {}

    def update(self, event: StreamEvent) -> None:
        if event.event_type == "react_step" and isinstance(event.data, ReActStep):
            step = event.data
            self.steps[step.step] = step
            # A step arrives once per update, so the calls are counted from the steps.
            self.tool_usage = Counter(s.action for s in self.steps.values() if s.action)
        elif event.event_type == "query" and isinstance(event.data, str):
            self.query = event.data
        elif event.event_type in ("final", "final_answer") and isinstance(event.data, str):
            self.final_answer = event.data

    def render(self) -> RenderableType:
        elements = []

        # Header
        elements.append(
            Panel(
                f"Query: {self.query}",
                title="[bold cyan]ReAct Agent (Reason + Act)[/bold cyan]",
                border_style="cyan",
            )
        )

        if not self.steps and not self.final_answer:
            elements.append(Text("Thinking...", style="dim italic"))
            return Group(*elements)

        # Render each step as a swimlane table
        for step_num in sorted(self.steps.keys()):
            step = self.steps[step_num]

            table = Table(show_header=True, expand=True, title=f"Step {step_num}/{self.max_steps}")
            table.add_column("Thought", style="blue", width=25)
            table.add_column("Action", style="yellow", width=20)
            table.add_column("Observation", style="green", width=25)

            thought = step.thought[:100] + "..." if len(step.thought) > 100 else step.thought

            if step.action:
                action = f"{step.action}\n[{step.action_input}]"
            else:
                action = "─"

            if step.observation:
                obs = (
                    step.observation[:100] + "..."
                    if len(step.observation) > 100
                    else step.observation
                )
            elif step.status == TaskStatus.RUNNING:
                obs = "Waiting..."
            else:
                obs = "─"

            table.add_row(thought, action, obs)
            elements.append(table)

            # Arrow between steps
            if step_num < max(self.steps.keys()):
                elements.append(Text("                    │\n                    ▼", style="dim"))

        # Final answer
        if self.final_answer:
            tool_summary = "  ".join(
                [
                    f"{tool}: {count} call{'s' if count > 1 else ''}"
                    for tool, count in self.tool_usage.items()
                ]
            )

            elements.append(
                Panel(
                    Group(
                        prose(self.final_answer),
                        *([Text(f"\nTools: {tool_summary}", style="dim")] if tool_summary else []),
                    ),
                    title="[bold green]Final Answer[/bold green]",
                    border_style="green",
                )
            )

        return Group(*elements)

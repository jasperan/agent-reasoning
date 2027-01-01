# src/visualization/base.py
import re
from abc import ABC, abstractmethod
from typing import Generator

from rich.console import Console, RenderableType
from rich.live import Live
from rich.markdown import Markdown

from .models import StreamEvent

_LATEX_SYMBOLS = {
    r"\times": "×",
    r"\cdot": "·",
    r"\div": "÷",
    r"\approx": "≈",
    r"\neq": "≠",
    r"\leq": "≤",
    r"\geq": "≥",
    r"\implies": "⇒",
    r"\Rightarrow": "⇒",
    r"\rightarrow": "→",
    r"\quad": " ",
}


_MATH = re.compile(
    r"\$\$(.+?)\$\$"
    r"|\\\[(.+?)\\\]"
    r"|\\\((.+?)\\\)"
    # A lone dollar sign before a number is money, unless another closes the number.
    r"|(?<![\\$])\$(\d[\d.,]*)\$(?!\d)"
    r"|(?<![\\$])\$(?![\s\d])((?:\\.|[^$\n\\])+?)(?<!\s)\$(?!\d)",
    re.DOTALL,
)


def plain_math(text: str) -> str:
    """Text with its LaTeX written the way a terminal can show it."""

    def plain(match: re.Match) -> str:
        math = next(group for group in match.groups() if group)
        math = re.sub(r"\\(?:text|mathbf|mathrm|textbf|boxed)\{([^{}]*)\}", r"\1", math)
        math = re.sub(r"\\d?frac\{([^{}]*)\}\{([^{}]*)\}", r"\1/\2", math)
        for command, symbol in _LATEX_SYMBOLS.items():
            math = math.replace(command, symbol)
        return math.replace(r"\$", "$").strip()

    return _MATH.sub(plain, text).replace(r"\$", "$")


def prose(text: str) -> Markdown:
    """A model's reply as Markdown that keeps its line breaks."""
    return Markdown(re.sub(r"(?<=\S)\n(?=\S)", "  \n", plain_math(text)))


class BaseVisualizer(ABC):
    """Base class for all visualizers."""

    def __init__(self, console: Console = None):
        self.console = console or Console()
        self.state = {}

    @abstractmethod
    def render(self) -> RenderableType:
        """Return current Rich renderable for the visualization state."""
        pass

    @abstractmethod
    def update(self, event: StreamEvent) -> None:
        """Update internal state with new event."""
        pass

    def reset(self) -> None:
        """Reset visualizer state."""
        self.state = {}

    def run(self, event_stream: Generator[StreamEvent, None, None]) -> None:
        """Run visualization with live updates."""
        with Live(
            self.render(), console=self.console, refresh_per_second=10, vertical_overflow="visible"
        ) as live:
            for event in event_stream:
                self.update(event)
                live.update(self.render())

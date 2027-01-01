import re

from agent_reasoning.agents.base import BaseAgent
from agent_reasoning.agents.parsing import AnswerSplitter
from agent_reasoning.config import DEFAULT_MODEL
from agent_reasoning.visualization.models import ChainStep, StreamEvent

# Step markers: "Step 2", "2." at line start, "**Step 2" at line start.
_STEP_PATTERN = re.compile(
    r"(?:Step\s*(\d+)|^(\d+)\.|^\*\*Step\s*(\d+))", re.MULTILINE | re.IGNORECASE
)
# A marker (or the beginning of one) at the end of the response that the next
# chunk may complete: "Ste" + "p 3", "Step " + "3", "**" + "Step 3".
_INCOMPLETE_MARKER = re.compile(
    r"(?:(?:^|\n)\*{1,2}(?:S|St|Ste|Step)?\s*\d*|(?:S|St|Ste|Step)\s*\d*)$",
    re.IGNORECASE,
)
# Longest incomplete marker above is well under this many characters.
_UNSAFE_TAIL = 32


def _next_scan_start(text, last_match):
    """Offset from which the next chunk's scan has to start.

    The response only grows at the end, so matches starting before this offset
    are final. The scan restarts only when the previous scan ended on a match
    that may still grow ("Step 1" -> "Step 12") or on an unfinished marker.
    """
    n = len(text)
    if last_match is not None and last_match.end() == n:
        return last_match.start()
    if text[-1:].isdigit():
        # A line that so far holds only digits may become an "N." marker.
        i = n
        while i > 0 and text[i - 1].isdigit():
            i -= 1
        if i == 0 or text[i - 1] == "\n":
            return i
    match = _INCOMPLETE_MARKER.search(text, max(0, n - _UNSAFE_TAIL))
    if match is None:
        return n
    start = match.start()
    if text[start] == "\n":
        start += 1
    return start


def _line_start(text, position):
    """Start of the line holding ``position``, if only markup such as "### **" precedes it."""
    start = text.rfind("\n", 0, position) + 1
    return position if text[start:position].strip("#* ") else start


class CoTAgent(BaseAgent):
    run_label = "Processing query with Chain-of-Thought: {query}"
    run_prefix = "Reasoning: "

    def __init__(self, model=DEFAULT_MODEL, **kwargs):
        super().__init__(model, **kwargs)
        self.name = "CoTAgent"
        self.color = "blue"

    def _reason(self, query):
        """Structured event streaming for visualization."""
        yield StreamEvent(event_type="query", data=query)

        # Injecting CoT instruction
        prompt = (
            f"Question: {query}\n\n"
            "Instruction: Think step-by-step to answer the question. "
            "Break down the reasoning process clearly. "
            "Number each step (Step 1, Step 2, etc.). "
            "Provide a detailed final answer."
        )

        full_response = ""
        current_step = ChainStep(step=1, content="")
        yield StreamEvent(event_type="chain_step", data=current_step)
        yield StreamEvent(event_type="text", data="Reasoning:\n")

        # Stream the thought process
        scan_from = 0
        last_match = None
        last_step_num = None
        step_start = 0
        named_steps = False
        splitter = AnswerSplitter(query)
        for chunk in self.client.generate(prompt):
            full_response += chunk
            for text, is_answer in splitter.feed(chunk):
                yield StreamEvent(event_type="text", data=text, is_answer=is_answer)

            # Check if we've started a new step (e.g., "Step 2:", "2.", "**Step 2").
            # Only the tail added since the last scan can hold a new or extended
            # marker, so the whole response is not re-scanned on every chunk.
            for match in _STEP_PATTERN.finditer(full_response, scan_from):
                last_match = match
                # Once the reply says "Step 1", a bare "2." is a list inside a step.
                if match.group(2) and named_steps:
                    continue
                named_steps = named_steps or not match.group(2)
                last_step_num = int(match.group(1) or match.group(2) or match.group(3))

            if last_step_num is not None and last_step_num > current_step.step:
                # Complete the previous step
                next_start = _line_start(full_response, last_match.start())
                current_step.content = full_response[step_start:next_start].rstrip()
                step_start = next_start
                current_step.is_final = False
                yield StreamEvent(event_type="chain_step", data=current_step, is_update=True)

                # Start new step
                current_step = ChainStep(step=last_step_num, content="")
                yield StreamEvent(event_type="chain_step", data=current_step)

            # Update current step content
            current_step.content = full_response[step_start:]
            yield StreamEvent(event_type="chain_step", data=current_step, is_update=True)
            scan_from = _next_scan_start(full_response, last_match)

        for text, is_answer in splitter.close():
            yield StreamEvent(event_type="text", data=text, is_answer=is_answer)

        # Mark final step
        current_step.is_final = True
        current_step.total_steps = current_step.step
        yield StreamEvent(event_type="chain_step", data=current_step, is_update=True)

        yield StreamEvent(event_type="final", data=splitter.answer.strip() or full_response)

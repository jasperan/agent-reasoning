import re

from termcolor import colored

from agent_reasoning.agents.base import BaseAgent
from agent_reasoning.agents.parsing import CRITIQUE_MAX_TOKENS
from agent_reasoning.config import DEFAULT_MODEL
from agent_reasoning.visualization.models import ReflectionIteration, StreamEvent


class SelfReflectionAgent(BaseAgent):
    def __init__(self, model=DEFAULT_MODEL, max_turns=5, **kwargs):
        super().__init__(model, **kwargs)
        self.name = "SelfReflectionAgent"
        self.color = "green"
        self.max_turns = max_turns

    run_label = "Processing query with Self-Reflection: {query}"

    def stream(self, query):
        """Yield text chunks for terminal streaming."""
        for event in self.stream_structured(query):
            if event.event_type == "text":
                yield event.data
            elif event.event_type == "iteration":
                iteration = event.data
                if iteration.is_correct:
                    yield colored("\n[Critique passed. Answer is correct.]\n", "green")

    def _reason(self, query):
        """Structured event streaming for visualization."""
        current_answer = ""

        yield StreamEvent(event_type="query", data=query)

        # 1. Initial Attempt
        yield StreamEvent(event_type="text", data="[Drafting initial response...]\n")
        initial_prompt = f"Answer the following question: {query}"

        iteration = ReflectionIteration(iteration=1, draft="")
        yield StreamEvent(event_type="iteration", data=iteration)
        yield StreamEvent(event_type="phase", data="draft")

        self._reserve()
        yield StreamEvent(event_type="text", data="Initial Draft: ")
        for chunk in self.client.generate(initial_prompt):
            current_answer += chunk
            iteration.draft = current_answer
            yield StreamEvent(event_type="iteration", data=iteration, is_update=True)
            yield StreamEvent(event_type="text", data=chunk)
        yield StreamEvent(event_type="text", data="\n\n")

        # 2. Reflection Loop
        for turn in range(self.max_turns):
            # A critique is only worth a call if a revision can follow it.
            if not self._reserve(keep=1):
                yield StreamEvent(event_type="text", data=self._budget_reached_msg)
                break
            yield StreamEvent(
                event_type="text", data=f"\n[Reflection Turn {turn + 1}/{self.max_turns}]\n"
            )

            # Create new iteration for turns > 0
            if turn > 0:
                iteration = ReflectionIteration(iteration=turn + 1, draft=current_answer)
                yield StreamEvent(event_type="iteration", data=iteration)

            # Critique
            yield StreamEvent(event_type="phase", data="critique")
            critique_prompt = f"Review the following answer to the question: '{query}'.\nAnswer: '{current_answer}'.\nIf the answer is correct and complete, output ONLY 'CORRECT'. Otherwise, list the errors."
            critique = ""
            yield StreamEvent(event_type="text", data="Critique: ")
            for chunk in self.client.generate(critique_prompt, num_predict=CRITIQUE_MAX_TOKENS):
                critique += chunk
                iteration.critique = critique
                yield StreamEvent(event_type="iteration", data=iteration, is_update=True)
                yield StreamEvent(event_type="text", data=chunk)
            yield StreamEvent(event_type="text", data="\n")

            if re.fullmatch(r"\W*CORRECT\W*", critique.upper()):
                iteration.is_correct = True
                yield StreamEvent(event_type="iteration", data=iteration, is_update=True)
                break

            # Improvement
            self._reserve()
            yield StreamEvent(event_type="phase", data="improvement")
            yield StreamEvent(event_type="text", data="Refining Answer...\n")
            improvement_prompt = f"Original Question: {query}\nCurrent Answer: {current_answer}\nCritique: {critique}\n\nProvide the corrected final answer."

            new_answer = ""
            for chunk in self.client.generate(improvement_prompt):
                new_answer += chunk
                iteration.improvement = new_answer
                yield StreamEvent(event_type="iteration", data=iteration, is_update=True)
                yield StreamEvent(event_type="text", data=chunk)
            yield StreamEvent(event_type="text", data="\n")
            current_answer = new_answer

        yield StreamEvent(event_type="text", data="\nFinal Result: ")
        yield StreamEvent(event_type="text", data=current_answer, is_answer=True)
        yield StreamEvent(event_type="text", data="\n")
        yield StreamEvent(event_type="final", data=current_answer)

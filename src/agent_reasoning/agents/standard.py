from agent_reasoning.agents.base import BaseAgent
from agent_reasoning.config import DEFAULT_MODEL
from agent_reasoning.visualization.models import StreamEvent


class StandardAgent(BaseAgent):
    run_label = "Processing query: {query}"
    run_prefix = "Answer: "
    trace_is_answer = True

    def __init__(self, model=DEFAULT_MODEL, **kwargs):
        super().__init__(model, **kwargs)
        self.name = "StandardAgent"
        self.color = "cyan"

    def _reason(self, query):
        yield StreamEvent(event_type="query", data=query)
        prompt = f"Question: {query}\n\nAnswer:"
        answer = ""
        for chunk in self.client.generate(prompt):
            answer += chunk
            yield StreamEvent(event_type="text", data=chunk)
        yield StreamEvent(event_type="final", data=answer)

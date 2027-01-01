import re

from agent_reasoning.agents.base import BaseAgent
from agent_reasoning.agents.parsing import BRIEF_REPLY_MAX_TOKENS
from agent_reasoning.config import DEFAULT_MODEL
from agent_reasoning.visualization.models import MetaClassification, StreamEvent


class MetaReasoningAgent(BaseAgent):
    """Meta-reasoning: classifies queries and runs the strategy set for their kind."""

    ROUTING_TABLE = {
        "math": "cot",
        "logic": "tot",
        "creative": "reflection",
        "factual": "react",
        "multi_step": "decomposed",
        "code": "recursive",
        "debate_worthy": "debate",
        "analogical": "analogical",
        "philosophical": "socratic",
        "planning": "least_to_most",
        "general": "cot",
    }

    def __init__(self, model=DEFAULT_MODEL, **kwargs):
        super().__init__(model, **kwargs)
        self.name = "MetaReasoningAgent"
        self.color = "white"

    def _classify_query(self, query):
        """Classify query into a category using a single LLM call."""
        categories = ", ".join(self.ROUTING_TABLE.keys())
        prompt = (
            f"Classify this query into exactly ONE category.\n"
            f"Categories: {categories}\n\n"
            f"Query: {query}\n\n"
            f"Output format:\nCATEGORY: <category>\nCONFIDENCE: <0.0-1.0>\nREASON: <brief reason>"
        )
        response = ""
        for chunk in self.client.generate(prompt, stream=False, num_predict=BRIEF_REPLY_MAX_TOKENS):
            response += chunk

        cat_match = re.search(r"CATEGORY:\s*(\w+)", response, re.IGNORECASE)
        conf_match = re.search(r"CONFIDENCE:\s*(\d+(?:\.\d+)?|\.\d+)", response)
        reason_match = re.search(r"REASON:\s*(.*?)(?:\n|$)", response)

        query_type = cat_match.group(1).lower() if cat_match else "general"
        if query_type not in self.ROUTING_TABLE:
            query_type = "general"

        return {
            "query_type": query_type,
            "confidence": float(conf_match.group(1)) if conf_match else 0.5,
            "reasoning": reason_match.group(1).strip() if reason_match else "",
        }

    run_label = "Meta-reasoning on query: {query}"

    def _reason(self, query):
        """Structured event streaming for visualization."""
        # Lazy import: the registry in agents/__init__ imports this module
        from agent_reasoning.agents import AGENT_MAP

        yield StreamEvent(event_type="query", data=query)
        yield StreamEvent(event_type="text", data="Meta-Reasoning: classifying query...\n")

        # Classify, unless the only call left is needed for the answer
        if self._reserve(keep=1):
            classification = self._classify_query(query)
        else:
            classification = {
                "query_type": "general",
                "confidence": 0.0,
                "reasoning": "no call budget left to classify",
            }
        strategy = self.ROUTING_TABLE[classification["query_type"]]

        meta = MetaClassification(
            query_type=classification["query_type"],
            confidence=classification["confidence"],
            selected_strategy=strategy,
            reasoning=classification["reasoning"],
        )
        yield StreamEvent(event_type="meta_classification", data=meta)
        yield StreamEvent(
            event_type="text",
            data=f"\nClassification: {classification['query_type']} "
            f"(confidence: {classification['confidence']:.1f})\n"
            f"Selected strategy: {strategy}\n"
            f"Reason: {classification['reasoning']}\n\n",
        )

        # Route to selected agent
        remaining = None
        if getattr(self, "max_calls", None) is not None:
            remaining = self.max_calls - self._call_count
        agent = AGENT_MAP[strategy](model=self.client.model, max_calls=remaining)
        agent.client = self.client  # same endpoint, settings and usage counters

        yield StreamEvent(event_type="text", data=f"--- Delegating to {agent.name} ---\n\n")

        # Delegate and forward all events
        for event in agent.stream_structured(query):
            yield event

from collections import Counter

from agent_reasoning.agents.base import BaseAgent
from agent_reasoning.agents.parsing import answer_key, find_final_answer, stated_answer
from agent_reasoning.config import DEFAULT_MODEL
from agent_reasoning.visualization.models import StreamEvent, TaskStatus, VotingSample

_FINISH = (
    "If the answer is short (a number, a name, an option or a phrase), finish with the line "
    "'Final Answer: <answer>'."
)


class AutoAgent(BaseAgent):
    """Spend calls only where the model is unsure.

    Answers directly, then checks with one step-by-step attempt. If the two agree, that is
    the answer. If not, further attempts vote until one answer leads by ``lead``, which is
    early-stopped self-consistency (Aggarwal et al., 2023). Requests without a short,
    comparable answer cannot be voted on and return the step-by-step reply.
    """

    run_label = "Processing query with Auto: {query}"

    def __init__(self, model=DEFAULT_MODEL, max_samples=10, lead=2, **kwargs):
        super().__init__(model, **kwargs)
        self.name = "AutoAgent"
        self.color = "green"
        self.max_samples = max_samples
        self.lead = lead

    def _attempt(self, sample, title, prompt):
        """Stream one call into ``sample`` and return its comparable answer ("" if none)."""
        yield StreamEvent(event_type="text", data=f"\n**[{title}]**\n")
        yield StreamEvent(event_type="sample", data=sample)
        for chunk in self.client.generate(prompt):
            sample.reasoning += chunk
            yield StreamEvent(event_type="sample", data=sample, is_update=True)
            yield StreamEvent(event_type="text", data=chunk)
        sample.answer = find_final_answer(sample.reasoning)
        sample.status = TaskStatus.COMPLETED
        yield StreamEvent(event_type="sample", data=sample, is_update=True)
        yield StreamEvent(event_type="text", data="\n")
        return answer_key(sample.answer)

    def _reason(self, query):
        yield StreamEvent(event_type="query", data=query)

        self._reserve()
        direct = VotingSample(id=1, status=TaskStatus.RUNNING)
        direct_key = yield from self._attempt(
            direct, "Direct answer", f"Question: {query}\n\nAnswer directly. {_FINISH}"
        )

        prompt = f"Question: {query}\n\nThink step by step to answer the question. {_FINISH}"
        votes = Counter()
        replies = {}  # answer key -> first reply that gave it
        fallback = direct.reasoning
        verdict = "No majority within the limit; using the most frequent answer"

        for i in range(self.max_samples):
            if not self._reserve():
                verdict = f"Call budget of {self.max_calls} reached"
                break
            sample = VotingSample(id=i + 2, status=TaskStatus.RUNNING)
            title = "Check" if i == 0 else f"Vote {i + 1}"
            key = yield from self._attempt(sample, title, prompt)
            if key:
                votes[key] += 1
                replies.setdefault(key, sample.reasoning)

            if i == 0:
                fallback = sample.reasoning
                if not key and not direct_key:
                    verdict = "Open-ended request; nothing to vote on"
                    break
                if key and key == direct_key:
                    verdict = "Direct answer confirmed"
                    break
            ranked = votes.most_common(2)
            if ranked:
                runner_up = ranked[1][1] if len(ranked) > 1 else 0
                if ranked[0][1] - runner_up >= self.lead:
                    verdict = f"Settled by vote, {ranked[0][1]} to {runner_up}"
                    break

        answer = replies[votes.most_common(1)[0][0]] if votes else fallback
        yield StreamEvent(event_type="voting_complete", data=True)
        yield StreamEvent(event_type="text", data=f"\n[{verdict}]\n")
        yield StreamEvent(event_type="final", data=stated_answer(answer))

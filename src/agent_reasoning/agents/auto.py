import re
from collections import Counter

from agent_reasoning.agents.base import BaseAgent
from agent_reasoning.agents.parsing import (
    answer_key,
    asks_for_text,
    find_final_answer,
    is_value,
    stated_answer,
)
from agent_reasoning.config import DEFAULT_MODEL
from agent_reasoning.visualization.models import StreamEvent, TaskStatus, VotingSample

_FINISH = (
    "If the answer is short (a number, a name, an option or a phrase), finish with the line "
    "'Final Answer: <answer>'."
)

# A direct reply that says more than this besides its answer is a text, not an answer.
_REMARK_LENGTH = 160
# A closing line of more words is a sentence, which may only sum up the text above it.
_NAME_LENGTH = 4
# Sentences of more words than this never match each other. The title of a book still can.
_MATCHING_LENGTH = 8


def _says_it_all(answer):
    """Whether a closing line is a value or a name rather than a sentence."""
    return is_value(answer) or 0 < len(answer_key(answer).split()) <= _NAME_LENGTH


def _is_text(reply, was_asked_for):
    """Whether a direct reply is a piece of writing, with or without a closing answer line."""
    answer = find_final_answer(reply)
    if is_value(answer) and not was_asked_for:
        return False
    rest = reply.replace(answer, "") if answer else reply
    rest = re.sub(r"[*_#\s]*Final Answer[*_\s]*:[*_\s]*\Z", "", rest, flags=re.IGNORECASE).strip()
    return "\n" in rest or len(rest) > _REMARK_LENGTH


class AutoAgent(BaseAgent):
    """Spend calls only where the model is unsure.

    Answers directly, then checks with one step-by-step attempt. If the two agree, that is
    the answer. If not, further attempts vote until one answer leads by ``lead``, which is
    early-stopped self-consistency (Aggarwal et al., 2023). A request for a piece of writing
    has no short answer to vote on, so it ends after the check with the whole reply. So does
    any run whose replies never agree on a value or a name, at the latest when votes run out.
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
        # The model may close a text with "Final Answer: See the draft above." all the same.
        # A list of five things can even end in "Final Answer: 5", so the request comes first.
        was_asked_for = asks_for_text(query)
        is_text = _is_text(direct.reasoning, was_asked_for)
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
                if key and key == direct_key:
                    verdict = "Direct answer confirmed"
                    break
                # Two attempts at a text never end alike. A name of one or two words may.
                length = _MATCHING_LENGTH
                if is_text:
                    length = 0 if "```" in direct.reasoning else 2
                votable = [
                    k for k in (key, direct_key) if is_value(k) or 0 < len(k.split()) <= length
                ]
                if not votable or (is_text and was_asked_for):
                    verdict = "Open-ended request; nothing to vote on"
                    break
            ranked = votes.most_common(2)
            if ranked:
                runner_up = ranked[1][1] if len(ranked) > 1 else 0
                if ranked[0][1] - runner_up >= self.lead:
                    verdict = f"Settled by vote, {ranked[0][1]} to {runner_up}"
                    break

        key, count = votes.most_common(1)[0] if votes else ("", 0)
        answer = replies.get(key, fallback)
        # A closing line can stand for its reply only if another reply agrees on it.
        agreed = count > 1 or (key and key == direct_key)
        if agreed and _says_it_all(key) and (not is_text or (is_value(key) and not was_asked_for)):
            answer = stated_answer(answer)
        yield StreamEvent(event_type="voting_complete", data=True)
        yield StreamEvent(event_type="text", data=f"\n[{verdict}]\n")
        yield StreamEvent(event_type="final", data=answer)

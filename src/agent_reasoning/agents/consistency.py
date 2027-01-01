import re
from collections import Counter

from agent_reasoning.agents.base import BaseAgent
from agent_reasoning.agents.parsing import answer_key, asks_for_text, is_value
from agent_reasoning.config import DEFAULT_MODEL
from agent_reasoning.visualization.models import StreamEvent, TaskStatus, VotingSample


class ConsistencyAgent(BaseAgent):
    # Accumulate the stream silently; no terminal echo or log line.
    run_label = ""
    run_echo = False

    def __init__(self, model=DEFAULT_MODEL, samples=5, **kwargs):
        super().__init__(model, **kwargs)
        self.name = "ConsistencyAgent"
        self.color = "cyan"
        self.samples = samples

    def stream(self, query):
        """Yield text chunks for terminal streaming."""
        for event in self.stream_structured(query):
            if event.event_type == "text":
                yield event.data
            elif event.event_type == "sample":
                sample = event.data
                if sample.status == TaskStatus.COMPLETED and not event.is_update:
                    yield f"\n   -> *Extracted Answer: {sample.answer}*\n"

    def _reason(self, query):
        """Structured event streaming for visualization."""
        yield StreamEvent(event_type="query", data=query)
        yield StreamEvent(
            event_type="text",
            data=f"Processing query via Self-Consistency (k={self.samples}): {query}\n",
        )

        samples = []

        # The k samples are independent LLM calls (identical prompt, temperature
        # sampling), so run them concurrently and replay the events per sample in
        # the original order. Budget checks happen up front, in sample order, so
        # the number of samples and the emitted event sequence match the
        # sequential run.
        allowed = []
        budget_exceeded = False
        for i in range(self.samples):
            if not self._check_budget():
                budget_exceeded = True
                break
            allowed.append(i)

        prompt = (
            f"Question: {query}\nThink step-by-step to answer "
            "this question. End your answer with 'Final Answer: <answer>'."
        )

        def fetch_chunks(_index):
            return list(self.client.generate(prompt, temperature=0.7, stream=True))

        for i, chunks in zip(allowed, self._parallel_map(fetch_chunks, allowed)):
            sample = VotingSample(id=i + 1, status=TaskStatus.RUNNING)
            samples.append(sample)
            yield StreamEvent(event_type="sample", data=sample)

            yield StreamEvent(event_type="text", data=f"\n**[Path {i + 1}/{self.samples}]**\n")

            trace_content = ""
            for chunk in chunks:
                trace_content += chunk
                sample.reasoning = trace_content
                yield StreamEvent(event_type="sample", data=sample, is_update=True)
                yield StreamEvent(event_type="text", data=chunk)

            # Extract Final Answer
            match = re.search(r"Final Answer:\s*(.*)", trace_content, re.IGNORECASE)
            final_ans = match.group(1).strip() if match else ""
            if not final_ans.strip("*_`") or final_ans.startswith("```"):
                final_ans = "Unknown"

            sample.answer = final_ans
            sample.status = TaskStatus.COMPLETED
            yield StreamEvent(event_type="sample", data=sample, is_update=True)

        if budget_exceeded:
            yield StreamEvent(event_type="text", data=f"\n{self._budget_exceeded_msg}\n")

        # Majority Voting
        if not samples:
            yield StreamEvent(event_type="final", data="")
            return
        # Samples without a parsable answer abstain rather than vote for "Unknown".
        counter = Counter(
            answer_key(s.answer) or s.answer for s in samples if s.answer != "Unknown"
        )
        if counter:
            best_key, count = counter.most_common(1)[0]
            best_answer = next(
                s.answer for s in samples if (answer_key(s.answer) or s.answer) == best_key
            )
        else:
            best_key, count, best_answer = None, 0, samples[0].reasoning

        # Mark winners
        for sample in samples:
            key = answer_key(sample.answer) or sample.answer
            sample.votes = counter[key]
            sample.is_winner = key == best_key
            yield StreamEvent(event_type="sample", data=sample, is_update=True)

        yield StreamEvent(event_type="voting_complete", data=True)

        yield StreamEvent(event_type="text", data="\n---\n")
        yield StreamEvent(
            event_type="text",
            data=f"**Majority Logic:** {best_answer} ({count}/{self.samples} votes)\n",
        )
        was_asked_for = asks_for_text(query)
        if best_key and (was_asked_for or not is_value(best_answer)):
            # A name that most paths agree on is an answer. Any other wording may only sum up
            # the text that was asked for, so return that path whole.
            path = next(s.reasoning for s in samples if s.is_winner)
            words = re.findall(r"\w+", best_answer)
            is_name = (
                not was_asked_for
                and "```" not in path
                and (len(words) < 3 or len(words) < 6 and all(word[0].isupper() for word in words))
            )
            if "\n" in path.strip() and not (is_name and count * 2 > len(samples)):
                best_answer = path

        yield StreamEvent(event_type="text", data="\n**Final Consolidated Answer:**\n")
        yield StreamEvent(event_type="text", data=best_answer, is_answer=True)
        yield StreamEvent(event_type="text", data="\n")

        yield StreamEvent(event_type="final", data=best_answer)

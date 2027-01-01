from agent_reasoning.agents.base import BaseAgent
from agent_reasoning.agents.parsing import list_items
from agent_reasoning.config import DEFAULT_MODEL
from agent_reasoning.visualization.models import StreamEvent, SubTask, TaskStatus


class LeastToMostAgent(BaseAgent):
    # Accumulate the stream silently; no terminal echo or log line.
    run_label = ""
    run_echo = False

    def __init__(self, model=DEFAULT_MODEL, **kwargs):
        super().__init__(model, **kwargs)
        self.name = "LeastToMostAgent"
        self.color = "cyan"

    def _reason(self, query):
        def text(data):
            return StreamEvent(event_type="text", data=data)

        yield StreamEvent(event_type="query", data=query)
        yield text(f"Processing query via Least-to-Most Prompting: {query}\n")

        # 1. Decomposition into sub-questions (easy to hard)
        yield text("\n**Decomposing into sub-questions (easy -> hard)...**\n")
        decomp_prompt = f"To solve the question '{query}', list the sub-questions that need to be answered, starting from the easiest/foundational ones to the final question. Output as a numbered list."

        yield text("**Plan:**\n")
        plan_text = ""
        if self._reserve(keep=1):
            for chunk in self.client.generate(decomp_prompt):
                plan_text += chunk
                yield text(chunk)
        yield text("\n")

        # 2. Sequential Solving
        tasks = [
            SubTask(id=i, description=q, status=TaskStatus.PENDING)
            for i, q in enumerate(list_items(plan_text), start=1)
        ]
        for task in tasks:
            yield StreamEvent(event_type="task", data=task)
        history = ""

        for task in tasks:
            q = task.description
            if not self._reserve(keep=1):
                yield text(self._budget_reached_msg)
                break
            yield text(f"\n**Addressing:** `{q.splitlines()[0]}`\n")
            prompt = (
                f"Problem:\n{query}\n\nPrior sub-answers:\n{history}\n\n"
                f"Answer only this sub-question: {q}"
            )

            yield text("Answer: ")
            task.status = TaskStatus.RUNNING
            yield StreamEvent(event_type="task", data=task, is_update=True)
            answer = ""
            for chunk in self.client.generate(prompt):
                yield text(chunk)
                answer += chunk
                task.result = answer
                yield StreamEvent(event_type="task", data=task, is_update=True)
            yield text("\n")
            task.status = TaskStatus.COMPLETED
            task.progress = 1.0
            yield StreamEvent(event_type="task", data=task, is_update=True)

            history += f"Q: {q}\nA: {answer}\n"

        # 3. Answer the original problem from the worked sub-answers
        yield text("\n**Final answer:**\n")
        self._reserve()
        final_prompt = (
            f"Problem:\n{query}\n\nWorked sub-answers:\n{history}\n\n"
            "Give the final answer to the problem."
        )
        final_answer = ""
        for chunk in self.client.generate(final_prompt):
            final_answer += chunk
            yield StreamEvent(event_type="text", data=chunk, is_answer=True)
        yield StreamEvent(event_type="final", data=final_answer)

import threading
from abc import ABC
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import dataclass

from termcolor import colored

from agent_reasoning.client import OllamaClient
from agent_reasoning.config import DEFAULT_MODEL, MUSE_MODEL
from agent_reasoning.muse import MuseClient
from agent_reasoning.visualization.models import StreamEvent

# Upper bound on concurrent LLM requests issued by a single agent run.
MAX_PARALLEL_CALLS = 8


@dataclass
class ReasoningResult:
    """What a strategy concluded, kept apart from how it got there."""

    answer: str
    trace: str  # everything the strategy wrote
    steps: str = ""  # the trace without the answer
    calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0


class BaseAgent(ABC):
    """Base class for strategies.

    Implement ``_reason(query)`` as a generator of ``StreamEvent``s that ends with exactly
    one ``final`` event holding the answer. Text events that spell out that same answer
    carry ``is_answer=True``, so that callers can stream it and do not show it twice.
    Callers use ``solve`` for the answer, ``stream`` for the readable trace, or
    ``stream_structured`` for the raw events.
    """

    # run() behaviour, overridable per subclass:
    #   run_label   -> text shown by log_thought before streaming ("" disables it)
    #   run_prefix  -> coloured prefix printed inline before the stream (e.g. "Answer: ")
    #   run_echo    -> when True, stream chunks are printed to the terminal as they arrive
    run_label = "Processing query with {name}: {query}"
    run_prefix = None
    run_echo = True
    # Answer of the latest run; None until a ``final`` event has been produced.
    last_answer = None

    def __init__(
        self,
        model=DEFAULT_MODEL,
        base_url=None,
        think=None,
        system=None,
        options=None,
        **kwargs,
    ):
        client_class = MuseClient if model == MUSE_MODEL else OllamaClient
        self.client = client_class(
            model=model, base_url=base_url, think=think, system=system, options=options
        )
        self.name = "BaseAgent"
        self.color = "white"
        self._debug_event = kwargs.get("_debug_event", None)
        self._debug_cancelled = False
        self.max_calls = kwargs.get("max_calls", None)
        self._call_count = 0
        self._budget_lock = threading.Lock()

    def _debug_pause(self):
        """If in debug mode, pause until signaled."""
        if self._debug_event is not None and not self._debug_cancelled:
            self._debug_event.wait()
            self._debug_event.clear()

    def _validate_query(self, query):
        """Validate and normalize a query input.

        Raises ValueError if query is None. Converts non-string inputs to string.
        Returns the validated query string.
        """
        if query is None:
            raise ValueError("Query must not be None")
        if not isinstance(query, str):
            query = str(query)
        return query

    def _check_budget(self) -> bool:
        """Check if we're within call budget. Returns True if OK to proceed.

        Tolerates agents constructed via ``__new__`` (as some tests do) that
        skip ``__init__`` and therefore never set the budget attributes.
        """
        if not hasattr(self, "_call_count"):
            self._call_count = 0
        if not hasattr(self, "max_calls"):
            self.max_calls = None
        lock = getattr(self, "_budget_lock", None)
        if lock is None:
            lock = threading.Lock()
            self._budget_lock = lock
        with lock:
            self._call_count += 1
            if self.max_calls is not None and self._call_count > self.max_calls:
                return False
            return True

    def _reserve(self, calls=1, keep=0) -> bool:
        """Claim ``calls`` LLM calls if ``keep`` more would still fit in the budget.

        Strategies that finish with a synthesis call pass ``keep=1`` while exploring, so
        running out of budget shortens the exploration instead of losing the answer.
        """
        if getattr(self, "max_calls", None) is None:
            return True
        with self._budget_lock:
            if self._call_count + calls + keep > self.max_calls:
                return False
            self._call_count += calls
            return True

    @property
    def _budget_reached_msg(self) -> str:
        return f"\n[Call budget of {self.max_calls} reached; answering with what is known]\n"

    @property
    def _budget_exceeded_msg(self) -> str:
        return f"[Budget exceeded: {self._call_count}/{self.max_calls} LLM calls]"

    def _parallel_map(self, fn, items, max_workers=MAX_PARALLEL_CALLS):
        """Yield ``fn(item)`` for each item, running independent calls concurrently.

        Results are yielded in input order as soon as the earlier items are
        ready, so consumers can emit events deterministically while later calls
        are still in flight. Falls back to a plain sequential loop for zero/one
        item and whenever debug pausing is active (``_debug_event``), so the
        debug protocol keeps its one-step-at-a-time semantics.
        """
        items = list(items)
        if len(items) <= 1 or getattr(self, "_debug_event", None) is not None:
            for item in items:
                yield fn(item)
            return
        pool = ThreadPoolExecutor(max_workers=min(len(items), max_workers))
        try:
            yield from pool.map(fn, items)
        finally:
            # On early consumer exit (e.g. client disconnect) don't block on
            # in-flight requests; pending ones are cancelled.
            pool.shutdown(wait=False, cancel_futures=True)

    def log_thought(self, message):
        print(colored(f"[{self.name}]: {message}", self.color))

    def run(self, query):
        """Drive the agent's stream, optionally echoing chunks to the terminal.

        Behaviour is parameterised by the ``run_label``, ``run_prefix`` and
        ``run_echo`` class attributes so subclasses rarely need to override it.
        """
        if self.run_label:
            self.log_thought(self.run_label.format(name=self.name, query=query))
        if self.run_echo and self.run_prefix:
            print(colored(self.run_prefix, self.color), end="", flush=True)
        full_response = ""
        for chunk in self.stream(query):
            if self.run_echo:
                print(colored(chunk, self.color), end="", flush=True)
            full_response += chunk
        if self.run_echo:
            print()
        return full_response

    def _reason(self, query):
        """Produce the strategy's events. Default: adapt a custom ``stream`` or ``run``."""
        if type(self).stream is not BaseAgent.stream:
            answer = ""
            for chunk in self.stream(query):
                answer += chunk
                yield StreamEvent(event_type="text", data=chunk, is_answer=True)
        else:
            answer = self.run(query) or ""
            yield StreamEvent(event_type="text", data=answer, is_answer=True)
        yield StreamEvent(event_type="final", data=answer)

    def stream_structured(self, query):
        """Yield the strategy's ``StreamEvent``s, remembering its final answer."""
        self.last_answer = None
        # closing(): an abandoned run must release its requests and workers right away.
        with closing(self._reason(query)) as events:
            for event in events:
                if event.event_type == "final":
                    self.last_answer = event.data
                yield event

    def stream(self, query):
        """Yield the human-readable trace. The answer alone is available from ``solve``."""
        with closing(self.stream_structured(query)) as events:
            for event in events:
                if event.event_type == "text":
                    yield event.data

    def stream_parts(self, query):
        """Yield the steps as ``("trace", chunk)``, then the answer as ``("answer", chunk)``.

        An answer that no text event was marked as being part of comes in one piece.
        """
        trace = ""
        answered = False
        with closing(self.stream_structured(query)) as events:
            for event in events:
                if event.event_type != "text":
                    continue
                trace += event.data
                if event.is_answer:
                    answered = True
                    yield "answer", event.data
                elif not answered:
                    yield "trace", event.data
        if not answered:
            yield "answer", trace if self.last_answer is None else self.last_answer

    def solve(self, query) -> ReasoningResult:
        """Run the strategy and return its final answer separately from its trace."""
        client = self.client
        before = (client.calls, client.prompt_tokens, client.completion_tokens)
        with closing(self.stream_structured(query)) as events:
            texts = [event for event in events if event.event_type == "text"]
        trace = "".join(event.data for event in texts)
        return ReasoningResult(
            answer=trace if self.last_answer is None else self.last_answer,
            trace=trace,
            steps="".join(event.data for event in texts if not event.is_answer),
            calls=client.calls - before[0],
            prompt_tokens=client.prompt_tokens - before[1],
            completion_tokens=client.completion_tokens - before[2],
        )

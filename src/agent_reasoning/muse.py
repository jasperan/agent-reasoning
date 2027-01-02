"""Muse-Glimmer, which Ollama cannot run: its own server speaks the OpenAI API."""

import json

from agent_reasoning.client import OllamaClient, OllamaError, _get_session
from agent_reasoning.config import MUSE_MODEL, get_muse_url

# Thinking counts against the limit, and this model cannot stop thinking.
MAX_TOKENS = 8192

# Ollama's names for the settings that this server has too.
_OPTIONS = {
    "num_predict": "max_tokens",
    **{name: name for name in ("temperature", "top_p", "top_k", "min_p", "seed")},
    **{name: name for name in ("presence_penalty", "frequency_penalty")},
}


def is_running():
    """Whether the Muse-Glimmer server answers."""
    import requests

    try:
        return _get_session().get(f"{get_muse_url()}/models", timeout=2).ok
    except requests.exceptions.RequestException:
        return False


def with_defaults(body):
    """An OpenAI chat request with what this model needs, where the caller has not chosen."""
    body = {k: v for k, v in body.items() if v is not None}
    if "max_completion_tokens" not in body:
        body.setdefault("max_tokens", MAX_TOKENS)
    body.setdefault("reasoning_effort", "low")
    return body


def parse_event(line):
    """The JSON in one line of an event stream, or ``None``."""
    data = line.removeprefix(b"data:").strip()
    return json.loads(data) if data.startswith(b"{") else None


def has_answer(message):
    """Whether a message, or a streamed piece of one, holds more than thinking."""
    return bool(message.get("content") or message.get("tool_calls"))


def no_answer(finish_reason):
    """The error for a reply that holds only thinking. The server calls that a success."""
    if finish_reason == "length":
        return OllamaError(
            f"'{MUSE_MODEL}' reached its token limit while thinking, before writing an answer. "
            "Raise max_tokens (num_predict in options), or leave it out."
        )
    return OllamaError(f"'{MUSE_MODEL}' ended its reply without an answer. Ask again.")


def _error_detail(body):
    error = body.get("error") or body.get("detail") or body
    return error.get("message", error) if isinstance(error, dict) else error


def _until(stops, chunks):
    """The text before the first stop sequence, also when one arrives in pieces."""
    held = max(map(len, stops)) - 1
    pending = ""
    for chunk in chunks:
        pending += chunk
        found = [i for i in map(pending.find, stops) if i >= 0]
        if found:
            yield pending[: min(found)]
            return
        ready = len(pending) - held
        if ready > 0:
            yield pending[:ready]
            pending = pending[ready:]
    yield pending


class MuseClient(OllamaClient):
    """``OllamaClient`` for the Muse-Glimmer server."""

    def __init__(self, model=MUSE_MODEL, base_url=None, **settings):
        super().__init__(model, base_url or get_muse_url(), **settings)

    def generate(
        self, prompt, system=None, stream=True, stop=None, timeout=(10, 600), **_for_ollama
    ):
        """Yield the text of the answer. Raises ``OllamaError`` when there is none.

        The sampling values and short limits of the strategies are left out. They are meant for
        models that can answer without thinking; this server has its own sampling defaults.
        """
        system = "\n\n".join(s for s in (self.system, system) if s)
        messages = [{"role": "system", "content": system}] if system else []
        messages.append({"role": "user", "content": prompt})
        with self._usage_lock:
            self.calls += 1
        text = self._answer(messages, timeout)
        # Cut here: the server would also stop where the thinking mentions a stop sequence.
        if stops := [s for s in (*self.options.get("stop", []), *(stop or [])) if s]:
            text = _until(stops, text)
        yield from text if stream else ["".join(text)]

    def _answer(self, messages, timeout):
        import requests

        body = {
            "model": self.model,
            "messages": messages,
            "stream": True,
            "stream_options": {"include_usage": True},
            # Ollama's "think" can also name an effort.
            "reasoning_effort": self.think if isinstance(self.think, str) else None,
        }
        body.update({_OPTIONS[k]: v for k, v in self.options.items() if k in _OPTIONS})
        if (body.get("max_tokens") or 0) < 1:  # Ollama's -1 means no limit
            body["max_tokens"] = None
        answered, finish_reason, pieces, usage = False, None, 0, None
        try:
            with _get_session().post(
                f"{self.base_url}/chat/completions",
                json=with_defaults(body),
                stream=True,
                timeout=timeout,
            ) as response:
                if not response.ok:
                    try:
                        detail = _error_detail(response.json())
                    except (ValueError, AttributeError):
                        detail = f"{response.status_code} {response.reason}"
                    raise OllamaError(f"The '{self.model}' server refused a request: {detail}")
                for event in filter(None, map(parse_event, response.iter_lines())):
                    if "error" in event:
                        raise OllamaError(
                            f"The '{self.model}' server failed: {_error_detail(event)}"
                        )
                    usage = event.get("usage") or usage
                    for choice in event.get("choices", []):
                        pieces += 1
                        finish_reason = choice.get("finish_reason") or finish_reason
                        if text := choice["delta"].get("content"):
                            answered = True
                            yield text
        except requests.exceptions.RequestException as e:
            raise OllamaError(
                f"Could not reach the '{self.model}' server at {self.base_url}. Ollama does not "
                f"run this model; docs/gateway.md says how to start it. {e}"
            ) from e
        finally:
            # A reply cut at a stop sequence has no totals; a piece is about one token.
            self._record_usage(
                {
                    "prompt_eval_count": usage["prompt_tokens"],
                    "eval_count": usage["completion_tokens"],
                }
                if usage
                else {"eval_count": pieces}
            )
        if not answered:
            raise no_answer(finish_reason)

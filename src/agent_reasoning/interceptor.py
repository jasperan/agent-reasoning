import logging

from agent_reasoning.agents import AGENT_MAP
from agent_reasoning.config import MUSE_MODEL

logger = logging.getLogger("ReasoningInterceptor")


class InvalidRequestError(ValueError):
    """The request cannot be served as asked."""


class UnknownStrategyError(InvalidRequestError):
    """The ``+strategy`` suffix of a model name is not in the registry."""


def parse_model(model):
    """Split ``"model+strategy"``; a bare model name means the ``standard`` strategy."""
    base_model, _, strategy = model.partition("+")
    strategy = strategy.lower().strip() or "standard"
    if strategy not in AGENT_MAP:
        raise UnknownStrategyError(
            f"Unknown strategy '{strategy}'. Available: {', '.join(sorted(AGENT_MAP))}"
        )
    return base_model, strategy


def _content_text(content):
    """Text of a message: a string, or OpenAI-style content parts."""
    if isinstance(content, list):
        return "\n".join(p.get("text", "") for p in content if p.get("type") == "text")
    return content or ""


def messages_to_prompt(messages):
    """Reduce a chat to ``(system, prompt)`` for strategies that take a single question.

    A lone user message is passed through untouched; with history, earlier turns are
    given as context ahead of the message to answer.
    """
    if not messages:
        raise InvalidRequestError("messages must not be empty")
    turns = [(m.get("role", "user"), _content_text(m.get("content"))) for m in messages]
    system = "\n\n".join(text for role, text in turns if role in ("system", "developer"))
    turns = [t for t in turns if t[0] not in ("system", "developer")]
    if not turns:
        raise InvalidRequestError("messages must contain a user message")
    *history, (_, prompt) = turns
    if history:
        transcript = "\n".join(f"{role.upper()}: {text}" for role, text in history)
        prompt = f"Conversation so far:\n{transcript}\n\nReply to this message:\n{prompt}"
    return system or None, prompt


class ReasoningInterceptor:
    """
    A drop-in replacement for a standard Ollama client object.
    It intercepts 'generate' and 'chat' calls, checks for reasoning strategies
    in the model name (e.g. 'gemma+cot'), and routes to the appropriate Agent.

    ``response`` holds the final answer and ``thinking`` the reasoning trace, the same
    split Ollama uses for thinking models.
    """

    def __init__(self, host=None):
        if host is None:
            from agent_reasoning.config import get_ollama_host

            host = get_ollama_host()
        self.host = host

    def generate(
        self,
        model,
        prompt,
        system=None,
        stream=False,
        options=None,
        think=None,
        trace=False,
        **kwargs,
    ):
        """
        Mimics ollama.generate signature.

        ``trace=True`` with ``stream=True`` puts the whole human-readable trace in
        ``response`` as it is produced, for terminals that display the reasoning live.
        """
        if kwargs:
            logger.warning("Ignoring unsupported arguments: %s", ", ".join(sorted(kwargs)))
        base_model, strategy = parse_model(model)
        host = None if base_model == MUSE_MODEL else self.host  # not served by Ollama
        agent = AGENT_MAP[strategy](
            model=base_model, base_url=host, system=system, options=options, think=think
        )

        if stream:
            return self._stream_generator(agent, prompt, model, trace)

        result = agent.solve(prompt)
        response = {
            "model": model,
            "response": result.answer,
            "done": True,
            "prompt_eval_count": result.prompt_tokens,
            "eval_count": result.completion_tokens,
        }
        if result.steps:
            response["thinking"] = result.steps
        return response

    def chat(self, model, messages, stream=False, **kwargs):
        """
        Mimics ollama.chat signature; ``message`` carries the reply.
        """
        system, prompt = messages_to_prompt(messages)
        reply = self.generate(model=model, prompt=prompt, system=system, stream=stream, **kwargs)
        if stream:
            return (self._as_chat(chunk) for chunk in reply)
        return self._as_chat(reply)

    @staticmethod
    def _as_chat(chunk):
        message = {"role": "assistant", "content": chunk["response"]}
        if "thinking" in chunk:
            message["thinking"] = chunk["thinking"]
        return {**chunk, "message": message}

    @staticmethod
    def _stream_generator(agent, prompt, model, trace=False):
        if trace:
            for chunk in agent.stream(prompt):
                yield {"model": model, "response": chunk, "done": False}
        else:
            for kind, text in agent.stream_parts(prompt):
                chunk = {"model": model, "response": "", "done": False}
                chunk["response" if kind == "answer" else "thinking"] = text
                yield chunk
        yield {"model": model, "response": "", "done": True}


# Usage alias to look like the module
Client = ReasoningInterceptor

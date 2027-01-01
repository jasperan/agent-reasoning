import json
import os
import threading

from agent_reasoning.config import DEFAULT_MODEL

# One pooled session for every client: agents create a fresh OllamaClient per
# request and multi-call strategies hit Ollama many times per query, so reusing
# keep-alive connections avoids a TCP handshake on every LLM call. The pool is
# sized for arena mode, which runs all agents concurrently.
# requests is imported on first use so importing this module stays cheap.
_SESSION = None


def _get_session():
    """Return the shared pooled requests session, creating it on first use."""
    global _SESSION
    if _SESSION is None:
        import requests
        from requests.adapters import HTTPAdapter

        session = requests.Session()
        session.mount("http://", HTTPAdapter(pool_connections=4, pool_maxsize=32))
        session.mount("https://", HTTPAdapter(pool_connections=4, pool_maxsize=32))
        _SESSION = session
    return _SESSION


def _forget_session():
    global _SESSION
    _SESSION = None


# +recursive runs code in a forked process. Calls from there need their own connections: on a
# shared one, each side can read parts of the other's reply.
if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=_forget_session)


class OllamaError(RuntimeError):
    """Ollama could not be reached, or refused or aborted a request."""


def _error_detail(response, exc):
    """Prefer Ollama's own ``{"error": ...}`` message over the bare HTTP status."""
    try:
        return response.json()["error"]
    except (ValueError, KeyError, TypeError):
        return exc


class OllamaClient:
    """Thin ``/api/generate`` client.

    ``system`` and ``options`` are caller-level settings applied to every request:
    ``system`` is prepended to a strategy's own system prompt and ``options`` override
    the sampling defaults (but not a strategy's explicit ``num_predict`` cap, which
    protects short parsed replies such as scores).
    """

    def __init__(self, model=DEFAULT_MODEL, base_url=None, think=None, system=None, options=None):
        if base_url is None:
            from agent_reasoning.config import get_ollama_host

            base_url = get_ollama_host()
        self.model = model
        self.base_url = base_url
        # Off unless asked for: the strategy supplies the reasoning, and a model that also
        # thinks can spend its whole token limit before it writes an answer.
        self.think = False if think is None else think
        self.system = system
        self.options = dict(options or {})
        if isinstance(self.options.get("stop"), str):
            self.options["stop"] = [self.options["stop"]]
        self.calls = 0
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self._usage_lock = threading.Lock()

    def _check_not_cut_off(self, body, answered):
        """An empty reply that hit the token limit is a failure, not an answer."""
        if not answered and body.get("done_reason") == "length":
            raise OllamaError(
                f"'{self.model}' reached its token limit before writing an answer. If it is a "
                "thinking model, pass think=False or raise num_predict and num_ctx in options."
            )

    def _record_usage(self, body):
        with self._usage_lock:
            self.prompt_tokens += body.get("prompt_eval_count") or 0
            self.completion_tokens += body.get("eval_count") or 0

    def generate(
        self,
        prompt,
        system=None,
        stream=True,
        temperature=0.7,
        top_k=40,
        top_p=0.9,
        num_predict=None,
        stop=None,
        # Seconds to connect and to wait for data: Ollama queues parallel requests, so a
        # request may sit behind several others before its first byte.
        timeout=(10, 600),
    ):
        """Yield response text. Raises ``OllamaError`` when the request fails."""
        url = f"{self.base_url}/api/generate"
        data = {
            "model": self.model,
            "prompt": prompt,
            "stream": stream,
            # Ollama only honours sampling parameters (and stop sequences)
            # inside "options"; top-level copies are silently ignored.
            "options": {
                "temperature": temperature,
                "top_k": top_k,
                "top_p": top_p,
                "num_predict": 2048,
                # Ollama's own default can be 4096, which multi-step prompts outgrow.
                "num_ctx": 16384,
                **self.options,
            },
        }
        if num_predict is not None:
            data["options"]["num_predict"] = num_predict
        if stop:
            data["options"]["stop"] = [*self.options.get("stop", []), *stop]
        system = "\n\n".join(s for s in (self.system, system) if s)
        if system:
            data["system"] = system
        # A strategy's own cap sizes a short reply such as a score. Thinking counts against
        # it, so a thinking model would hit the cap before writing anything.
        data["think"] = self.think if num_predict is None else False
        with self._usage_lock:
            self.calls += 1

        try:
            response = _get_session().post(url, json=data, stream=stream, timeout=timeout)
            try:
                try:
                    response.raise_for_status()
                except Exception as e:
                    # Read the body here: it is gone once the response is closed.
                    raise OllamaError(
                        f"Ollama refused a request for model '{self.model}': "
                        f"{_error_detail(response, e)}"
                    ) from e

                if stream:
                    lines = response.iter_lines()
                    answered = False
                    for line in lines:
                        if line:
                            body = json.loads(line)
                            if "error" in body:
                                raise OllamaError(
                                    f"Ollama failed while generating with '{self.model}': "
                                    f"{body['error']}"
                                )
                            if "response" in body:
                                answered = answered or bool(body["response"])
                                yield body["response"]
                            if body.get("done", False):
                                self._record_usage(body)
                                # Read to the end of the chunked body so the
                                # connection goes back to the pool for reuse.
                                for _ in lines:
                                    pass
                                self._check_not_cut_off(body, answered)
                                break
                else:
                    body = response.json()
                    self._record_usage(body)
                    self._check_not_cut_off(body, body.get("response"))
                    yield body.get("response", "")
            finally:
                # Release the connection even when the caller stops iterating early.
                response.close()

        except Exception as e:
            import requests

            if not isinstance(e, requests.exceptions.RequestException):
                raise
            raise OllamaError(
                f"Ollama request for model '{self.model}' at {self.base_url} failed: {e}"
            ) from e

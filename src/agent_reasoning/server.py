"""FastAPI server for Agent Reasoning Gateway.

Speaks the Ollama and OpenAI chat protocols. ``model+strategy`` runs a strategy; a bare
model name is forwarded to Ollama untouched, so tools, images and formats keep working.
"""

import argparse
import asyncio
import ipaddress
import json
import os
import queue
import socket
import threading
import time
import uuid
from datetime import datetime, timezone
from urllib.parse import urlsplit

try:
    from fastapi import FastAPI, Request
except ModuleNotFoundError:
    raise SystemExit(
        'The gateway needs the server extra. Install it with:\n  pip install "agent-reasoning[server]"'
    ) from None
from fastapi.responses import JSONResponse, PlainTextResponse, Response
from pydantic import BaseModel, ConfigDict

from agent_reasoning.agent_metadata import PRIMARY_AGENT_IDS, get_agent_list
from agent_reasoning.agents import AGENT_MAP
from agent_reasoning.client import OllamaError, _get_session
from agent_reasoning.config import DEFAULT_MODEL, get_ollama_host
from agent_reasoning.interceptor import (
    InvalidRequestError,
    messages_to_prompt,
    parse_model,
)
from agent_reasoning.streaming import coalesce_structured_lines, line_stream_response

# Store active debug sessions
debug_sessions = {}
debug_sessions_lock = threading.Lock()

app = FastAPI(title="Agent Reasoning Gateway")


# The name this server was told to listen on, which clients may then use.
app.state.own_host = os.environ.get("AGENT_REASONING_HOST", "")
# Endings that no public website can have.
_LOCAL_SUFFIXES = (".localhost", ".local", ".internal", ".lan", ".home.arpa")


def _is_local_name(host):
    """Whether a ``Host`` header names this server and not a website that resolves to it.

    A web page can point its own domain at 127.0.0.1 and so read from this server as if it
    were its own. It cannot do that with an address, or with a name that has no public domain.
    """
    try:
        name = urlsplit(f"//{host}").hostname or ""
    except ValueError:
        return False
    name = name.removesuffix(".")
    try:
        ipaddress.ip_address(name)
        return True
    except ValueError:
        pass
    own_names = (app.state.own_host.lower(), socket.gethostname().lower())
    return "." not in name or name.endswith(_LOCAL_SUFFIXES) or name in own_names


class _LocalClientsOnly:
    """Keep web pages out of every route. The server has no login and can run code.

    Programs may leave out the Content-Type, as with Ollama (``curl -d``). A browser, known by
    the headers it always adds, must send JSON: it then asks for permission first, which this
    server never gives to another site.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "lifespan":
            return await self.app(scope, receive, send)
        headers = scope["headers"]
        hosts = [v.decode("latin-1") for k, v in headers if k == b"host"]
        if not all(map(_is_local_name, hosts)):
            message = (
                f"Refused the host name {hosts[0]!r}. If it is this machine's, start the "
                "gateway with --host or AGENT_REASONING_HOST set to it."
            )
            return await JSONResponse({"error": message}, 403)(scope, receive, send)

        if any(k in (b"origin", b"sec-fetch-site") for k, _ in headers):
            types = [
                v.partition(b";")[0].strip().lower() for k, v in headers if k == b"content-type"
            ]
            if scope["method"] not in ("GET", "HEAD", "OPTIONS") and types != [b"application/json"]:
                message = "Requests from a browser need the header Content-Type: application/json."
                return await JSONResponse({"error": message}, 422)(scope, receive, send)
        else:
            headers = [(k, v) for k, v in headers if k != b"content-type"]
            scope = {**scope, "headers": [*headers, (b"content-type", b"application/json")]}
        await self.app(scope, receive, send)


app.add_middleware(_LocalClientsOnly)

# Constructor arguments that are not tunables. ``base_url`` would point the Ollama
# client at a caller-chosen host (SSRF).
_RESERVED_PARAMS = {"base_url", "model", "system", "options", "think"}


def _agent_params(params):
    """Caller-supplied hyperparameters minus reserved and server-internal arguments."""
    if not isinstance(params, dict):
        return {}
    return {
        k: v for k, v in params.items() if k not in _RESERVED_PARAMS and not str(k).startswith("_")
    }


class _GatewayRequest(BaseModel):
    # Unknown fields are kept so bare-model requests can be forwarded in full.
    model_config = ConfigDict(extra="allow")

    model: str
    parameters: dict = {}


class GenerateRequest(_GatewayRequest):
    prompt: str = ""
    system: str | None = None
    options: dict | None = None
    think: bool | str | None = None
    stream: bool = True
    # Stream the human-readable trace in ``response`` instead of only the answer.
    trace: bool = False


class ChatRequest(_GatewayRequest):
    messages: list[dict]
    options: dict | None = None
    think: bool | str | None = None
    tools: list | None = None
    stream: bool = True


class OpenAIChatRequest(_GatewayRequest):
    messages: list[dict]
    temperature: float | None = None
    top_p: float | None = None
    seed: int | None = None
    stop: str | list[str] | None = None
    max_tokens: int | None = None
    max_completion_tokens: int | None = None
    tools: list | None = None
    stream: bool | None = None

    def ollama_options(self):
        options = {
            "temperature": self.temperature,
            "top_p": self.top_p,
            "seed": self.seed,
            "stop": self.stop,
            "num_predict": self.max_completion_tokens or self.max_tokens,
        }
        return {k: v for k, v in options.items() if v is not None}


@app.exception_handler(InvalidRequestError)
def _bad_request(_request, exc):
    return JSONResponse({"error": str(exc)}, status_code=400)


@app.exception_handler(OllamaError)
def _bad_gateway(_request, exc):
    return JSONResponse({"error": str(exc)}, status_code=502)


def _upstream(method, path, body=None):
    import requests

    try:
        return _get_session().request(
            method, f"{get_ollama_host()}{path}", json=body, stream=True, timeout=(10, 600)
        )
    except requests.exceptions.RequestException as e:
        raise OllamaError(f"Could not reach Ollama at {get_ollama_host()}: {e}") from e


def _forward(method, path, body=None):
    """Relay a request to Ollama and stream its response back unchanged."""
    upstream = _upstream(method, path, body)
    media_type = upstream.headers.get("content-type", "application/json")
    if "ndjson" not in media_type and "event-stream" not in media_type:
        with upstream:
            return Response(upstream.content, upstream.status_code, media_type=media_type)

    def lines():
        with upstream:
            for line in upstream.iter_lines():
                yield line.decode() + "\n"

    return line_stream_response(lines(), media_type=media_type)


def _forward_request(path, request):
    return _forward("POST", path, request.model_dump(exclude_unset=True, exclude={"parameters"}))


def _create_agent(model, parameters=None, **settings):
    base_model, strategy = parse_model(model)
    return AGENT_MAP[strategy](model=base_model, **settings, **_agent_params(parameters))


def _reject_tools(request):
    if request.tools:
        raise InvalidRequestError(
            "Strategies do not call client tools; use the model name without '+strategy'."
        )


def _now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _done_fields(agent, started):
    return {
        "done": True,
        "done_reason": "stop",
        "total_duration": time.perf_counter_ns() - started,
        "prompt_eval_count": agent.client.prompt_tokens,
        "eval_count": agent.client.completion_tokens,
    }


def _ollama_reply(agent, prompt, model, stream, shape):
    """Run ``agent`` and answer in Ollama's format. ``shape(answer, trace)`` builds the body."""
    started = time.perf_counter_ns()

    def envelope(body):
        return {"model": model, "created_at": _now(), **body}

    if not stream:
        result = agent.solve(prompt)
        trace = None if agent.trace_is_answer else result.trace
        return envelope({**shape(result.answer, trace), **_done_fields(agent, started)})

    # The agent blocks on Ollama, so line_stream_response runs this in a worker thread.
    def lines():
        try:
            for kind, text in agent.stream_parts(prompt):
                body = shape(text, None) if kind == "answer" else shape("", text)
                yield json.dumps(envelope({**body, "done": False})) + "\n"
            yield json.dumps(envelope({**shape("", None), **_done_fields(agent, started)})) + "\n"
        except Exception as e:
            yield json.dumps({"error": str(e), "done": True}) + "\n"

    return line_stream_response(lines())


def _generate_shape(answer, trace):
    return {"response": answer, **({"thinking": trace} if trace is not None else {})}


def _chat_shape(answer, trace):
    message = {"role": "assistant", "content": answer}
    if trace is not None:
        message["thinking"] = trace
    return {"message": message}


@app.api_route("/", methods=["GET", "HEAD"], response_class=PlainTextResponse)
def root():
    """The ``ollama`` command and several apps ask for this before anything else."""
    return "Ollama is running"


@app.post("/api/generate")
def generate(request: GenerateRequest):
    """Ollama generate: ``response`` is the answer, ``thinking`` the reasoning trace."""
    if "+" not in request.model:
        return _forward_request("/api/generate", request)
    if not request.prompt:
        # Ollama's way to load or unload a model: ``ollama run`` and ``ollama stop`` send it.
        request.model, _ = parse_model(request.model)
        return _forward_request("/api/generate", request)
    agent = _create_agent(
        request.model,
        request.parameters,
        system=request.system,
        options=request.options,
        think=request.think,
    )
    if not (request.trace and request.stream):
        return _ollama_reply(agent, request.prompt, request.model, request.stream, _generate_shape)

    started = time.perf_counter_ns()

    def trace_lines():
        def line(body):
            return json.dumps({"model": request.model, "created_at": _now(), **body}) + "\n"

        try:
            for chunk in agent.stream(request.prompt):
                yield line({"response": chunk, "done": False})
            yield line({"response": "", **_done_fields(agent, started)})
        except Exception as e:
            message = f"\n\n[Error in Reasoning Agent: {e}]"
            yield line({"response": message, "error": str(e), "done": True})

    return line_stream_response(trace_lines())


@app.post("/api/chat")
def chat(request: ChatRequest):
    """Ollama chat."""
    if "+" not in request.model:
        return _forward_request("/api/chat", request)
    _reject_tools(request)
    system, prompt = messages_to_prompt(request.messages)
    agent = _create_agent(
        request.model,
        request.parameters,
        system=system,
        options=request.options,
        think=request.think,
    )
    return _ollama_reply(agent, prompt, request.model, request.stream, _chat_shape)


@app.post("/v1/chat/completions")
def openai_chat(request: OpenAIChatRequest):
    """OpenAI chat completions; the trace is returned as ``reasoning_content``."""
    if "+" not in request.model:
        return _forward_request("/v1/chat/completions", request)
    _reject_tools(request)
    system, prompt = messages_to_prompt(request.messages)
    agent = _create_agent(
        request.model, request.parameters, system=system, options=request.ollama_options()
    )
    head = {
        "id": f"chatcmpl-{uuid.uuid4().hex}",
        "created": int(time.time()),
        "model": request.model,
    }

    if not request.stream:
        result = agent.solve(prompt)
        message = {"role": "assistant", "content": result.answer}
        if not agent.trace_is_answer:
            message["reasoning_content"] = result.trace
        return {
            **head,
            "object": "chat.completion",
            "choices": [{"index": 0, "message": message, "finish_reason": "stop"}],
            "usage": {
                "prompt_tokens": result.prompt_tokens,
                "completion_tokens": result.completion_tokens,
                "total_tokens": result.prompt_tokens + result.completion_tokens,
            },
        }

    def event(delta, finish_reason=None):
        choice = {"index": 0, "delta": delta, "finish_reason": finish_reason}
        body = {**head, "object": "chat.completion.chunk", "choices": [choice]}
        return f"data: {json.dumps(body)}\n\n"

    def events():
        try:
            yield event({"role": "assistant", "content": ""})
            for kind, text in agent.stream_parts(prompt):
                yield event({"content" if kind == "answer" else "reasoning_content": text})
            yield event({}, "stop")
        except Exception as e:
            yield f"data: {json.dumps({'error': {'message': str(e)}})}\n\n"
        yield "data: [DONE]\n\n"

    return line_stream_response(events(), media_type="text/event-stream")


def _installed_models():
    upstream = _upstream("GET", "/api/tags")
    with upstream:
        if upstream.status_code != 200:
            raise OllamaError(f"Ollama returned status {upstream.status_code} for /api/tags")
        return upstream.json().get("models", [])


# What a strategy offers: text in, text out. Ollama's client turns a model's own thinking on
# when "thinking" is listed, which would run it inside every step of the strategy.
_CAPABILITIES = ["completion"]


def _with_strategies(models):
    """Each installed model followed by its ``+strategy`` variants."""
    strategies = sorted(s for s in PRIMARY_AGENT_IDS if s in AGENT_MAP)
    for model in models:
        yield model
        for strategy in strategies:
            name = f"{model['name']}+{strategy}"
            yield {**model, "name": name, "model": name, "capabilities": _CAPABILITIES}


@app.get("/api/tags")
def tags():
    """Installed Ollama models and every model+strategy combination."""
    return {"models": list(_with_strategies(_installed_models()))}


@app.get("/v1/models")
def openai_models():
    data = [
        {"id": m["name"], "object": "model", "created": 0, "owned_by": "library"}
        for m in _with_strategies(_installed_models())
    ]
    return {"object": "list", "data": data}


@app.get("/api/version")
def version():
    return _forward("GET", "/api/version")


@app.get("/api/ps")
def running_models():
    return _forward("GET", "/api/ps")


def _drop_strategy(body):
    return {k: v.partition("+")[0] if k in ("model", "name") else v for k, v in body.items()}


@app.post("/api/show")
def show(body: dict):
    """Details of the underlying model; the strategy suffix is dropped."""
    base = _drop_strategy(body)
    response = _forward("POST", "/api/show", base)
    if base == body or response.status_code != 200:
        return response
    return {**json.loads(response.body), "capabilities": _CAPABILITIES}


@app.post("/api/pull")
def pull(body: dict):
    """``ollama run`` downloads a model that is missing."""
    return _forward("POST", "/api/pull", _drop_strategy(body))


@app.post("/api/embed")
def embed(body: dict):
    return _forward("POST", "/api/embed", body)


@app.post("/api/generate_structured")
async def generate_structured(request: Request):
    """Structured streaming: yields StreamEvent objects as NDJSON."""
    body = await request.json()
    agent = _create_agent(body.get("model", DEFAULT_MODEL), body.get("parameters"))
    prompt = body.get("prompt", "")

    def event_lines():  # sync on purpose: runs in a worker thread (see _ollama_reply)
        try:
            # Cumulative-state updates carry the whole accumulated text on every
            # token; thin them out on the wire (final state of every object is
            # still emitted, text deltas are untouched).
            yield from coalesce_structured_lines(agent.stream_structured(prompt))
        except Exception as e:
            yield (
                json.dumps({"event_type": "error", "data": {"message": str(e)}, "is_update": False})
                + "\n"
            )
        else:
            # Final done marker
            yield json.dumps({"event_type": "done", "data": {}, "is_update": False}) + "\n"

    return line_stream_response(event_lines())


@app.get("/api/agents")
def list_agents():
    """List available reasoning agents with full metadata."""
    agents = get_agent_list()
    return {"agents": agents, "count": len(agents)}


@app.post("/api/debug/start")
async def debug_start(request: Request):
    body = await request.json()
    prompt = body.get("prompt", "")
    session_id = str(uuid.uuid4())[:8]
    step_event = threading.Event()
    event_queue = queue.Queue(maxsize=100)
    agent = _create_agent(
        body.get("model", DEFAULT_MODEL), body.get("parameters"), _debug_event=step_event
    )

    def run_agent():
        try:
            for event in agent.stream_structured(prompt):
                if agent._debug_cancelled:
                    break
                event_queue.put(event.to_dict())
                agent._debug_pause()
        except Exception as e:
            event_queue.put(
                {"event_type": "error", "data": {"message": str(e)}, "is_update": False}
            )
        finally:
            event_queue.put(None)  # sentinel

    thread = threading.Thread(target=run_agent, daemon=True)
    thread.start()

    with debug_sessions_lock:
        debug_sessions[session_id] = {
            "agent": agent,
            "event": step_event,
            "queue": event_queue,
            "thread": thread,
        }

    # Signal the first step so the agent starts
    step_event.set()

    return {"session_id": session_id}


@app.post("/api/debug/step")
async def debug_step(request: Request):
    body = await request.json()
    session_id = body.get("session_id", "")

    with debug_sessions_lock:
        if session_id not in debug_sessions:
            return JSONResponse({"error": "Session not found"}, status_code=404)
        session = debug_sessions[session_id]

    # Get the event from the queue without blocking the event loop
    loop = asyncio.get_event_loop()
    try:
        event = await loop.run_in_executor(None, lambda: session["queue"].get(timeout=30))
    except queue.Empty:
        return JSONResponse({"error": "Timeout waiting for event"}, status_code=408)

    if event is None:
        with debug_sessions_lock:
            debug_sessions.pop(session_id, None)
        return {"event": None, "done": True}

    # Signal agent to continue to next step
    session["event"].set()

    return {"event": event, "done": False}


@app.post("/api/debug/run")
async def debug_run(request: Request):
    body = await request.json()
    session_id = body.get("session_id", "")

    with debug_sessions_lock:
        if session_id not in debug_sessions:
            return JSONResponse({"error": "Session not found"}, status_code=404)
        session = debug_sessions[session_id]

    # Disable pausing
    session["agent"]._debug_event = None
    session["event"].set()

    # Drain remaining events without blocking the event loop
    loop = asyncio.get_event_loop()

    def drain_queue():
        events = []
        while True:
            try:
                event = session["queue"].get(timeout=10)
                if event is None:
                    break
                events.append(event)
            except queue.Empty:
                break
        return events

    events = await loop.run_in_executor(None, drain_queue)

    with debug_sessions_lock:
        debug_sessions.pop(session_id, None)
    return {"events": events}


@app.delete("/api/debug/{session_id}")
async def debug_cancel(session_id: str):
    with debug_sessions_lock:
        if session_id not in debug_sessions:
            return {"status": "not_found"}
        session = debug_sessions[session_id]

    session["agent"]._debug_cancelled = True
    session["event"].set()  # unblock if waiting

    with debug_sessions_lock:
        debug_sessions.pop(session_id, None)
    return {"status": "cancelled"}


def main():
    """Server entry point."""
    from agent_reasoning.config import get_config_file, set_ollama_host

    parser = argparse.ArgumentParser(description="Agent Reasoning Server")
    # Default to loopback: this server has no authentication, and the
    # "recursive" strategy executes LLM-authored Python. Binding every interface
    # by default would expose that code-execution path to the network.
    parser.add_argument(
        "--host",
        default=os.environ.get("AGENT_REASONING_HOST", "127.0.0.1"),
        help="Host to bind to (default: AGENT_REASONING_HOST or loopback; no authentication)",
    )
    parser.add_argument("--port", type=int, default=8080, help="Port to bind to")
    parser.add_argument(
        "--ollama-host", default=None, help="Ollama API endpoint (overrides config file)"
    )
    args = parser.parse_args()

    if args.ollama_host:
        set_ollama_host(args.ollama_host)
        os.environ.pop("AGENT_REASONING_OLLAMA_HOST", None)  # the option wins
        print(f"Using Ollama endpoint: {args.ollama_host} (saved in {get_config_file()})")
    else:
        print(f"Using Ollama endpoint: {get_ollama_host()}")

    import uvicorn

    app.state.own_host = args.host
    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()

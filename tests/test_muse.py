"""Muse-Glimmer: an OpenAI server beside Ollama, and a model that always thinks first."""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
from fastapi.testclient import TestClient  # noqa: E402

from agent_reasoning import client as client_module  # noqa: E402
from agent_reasoning import server  # noqa: E402
from agent_reasoning.client import OllamaClient, OllamaError  # noqa: E402
from agent_reasoning.config import MUSE_URL, get_muse_url  # noqa: E402
from agent_reasoning.interceptor import ReasoningInterceptor  # noqa: E402
from agent_reasoning.muse import MuseClient, _until  # noqa: E402

USER = [{"role": "user", "content": "hi"}]
TOOLS = [{"type": "function", "function": {"name": "add"}}]
CALL = [{"index": 0, "id": "1", "type": "function", "function": {"name": "add"}}]


@pytest.fixture
def muse(monkeypatch):
    """A loopback Muse-Glimmer server; yields the chat requests it got. Ollama is down."""
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, data, status=200, kind="application/json"):
            data = data if isinstance(data, bytes) else json.dumps(data).encode()
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            self.reply({"data": [{"id": "served-name"}]}, 200 if self.path == "/v1/models" else 404)

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen.append(body)
            if "too long" in body["messages"][-1]["content"]:
                return self.reply({"error": {"message": "prompt over the limit"}}, 400)
            finish, content, calls = (
                "stop",
                "Score: 0.9\nFinal Answer: 42 Observation: made up",
                None,
            )
            if body["max_tokens"] < 100:
                finish, content = "length", None
            elif body.get("tools"):
                finish, content, calls = "tool_calls", None, CALL
            usage = {"prompt_tokens": 3, "completion_tokens": 5}
            message = {"content": content, "reasoning_content": "hm", "tool_calls": calls}
            if not body.get("stream"):
                choice = {"index": 0, "message": message, "finish_reason": finish}
                return self.reply({"choices": [choice], "usage": usage})
            pieces = [content[i : i + 4] for i in range(0, len(content or ""), 4)]
            deltas = [{"reasoning_content": "Observation: hm"}, *({"content": p} for p in pieces)]
            deltas += [{"tool_calls": calls}] if calls else []
            choices = [{"index": 0, "delta": d, "finish_reason": None} for d in deltas]
            choices.append({"index": 0, "delta": {}, "finish_reason": finish})
            events = [*({"choices": [c]} for c in choices), {"choices": [], "usage": usage}]
            text = "".join(f"data: {json.dumps(e)}\n\n" for e in events) + "data: [DONE]\n\n"
            self.reply(text.encode(), kind="text/event-stream")

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.01}).start()
    monkeypatch.setattr(client_module, "_SESSION", None)
    monkeypatch.setenv("AGENT_REASONING_MUSE_URL", f"http://127.0.0.1:{httpd.server_port}/v1")
    monkeypatch.setenv("AGENT_REASONING_OLLAMA_HOST", "http://127.0.0.1:9")
    yield seen
    client_module._get_session().close()
    httpd.shutdown()
    httpd.server_close()


@pytest.fixture
def http(muse):
    return TestClient(server.app)


def text(chunks):
    return "".join(chunks)


@pytest.mark.parametrize("stream", [True, False])
def test_answer_comes_without_the_thinking(muse, stream):
    client = MuseClient(system="Be brief")
    answer = text(client.generate("hi", system="You judge", stream=stream))
    assert answer.startswith("Score: 0.9") and "hm" not in answer
    assert (client.calls, client.prompt_tokens, client.completion_tokens) == (1, 3, 5)
    assert muse[0]["messages"] == [
        {"role": "system", "content": "Be brief\n\nYou judge"},
        {"role": "user", "content": "hi"},
    ]


def test_a_strategys_short_limit_and_sampling_do_not_reach_a_thinking_model(muse):
    text(MuseClient().generate("hi", num_predict=8, temperature=0.8))
    assert muse[0]["max_tokens"] == 8192 and muse[0]["reasoning_effort"] == "low"
    assert not {"temperature", "top_p", "top_k", "stop"} & set(muse[0])


def test_the_callers_settings_do(muse):
    options = {"num_predict": 5000, "temperature": 0.2, "num_ctx": 9}
    text(MuseClient(options=options, think="high").generate("hi"))
    text(MuseClient(options={"num_predict": -1}, think=True).generate("hi"))
    assert (muse[0]["max_tokens"], muse[0]["temperature"]) == (5000, 0.2)
    assert muse[0]["reasoning_effort"] == "high" and "num_ctx" not in muse[0]
    assert (muse[1]["max_tokens"], muse[1]["reasoning_effort"]) == (8192, "low")


def test_stop_sequence_ends_the_answer_and_not_the_thinking(muse):
    client = MuseClient()
    answer = text(client.generate("hi", stop=["Observation:"]))
    assert answer == "Score: 0.9\nFinal Answer: 42 "
    assert "stop" not in muse[0] and client.completion_tokens > 0


@pytest.mark.parametrize("size", [1, 3, 50])
def test_until(size):
    def cut(written, *stops):
        pieces = [written[i : i + size] for i in range(0, len(written), size)]
        return text(_until(stops, pieces))

    assert cut("one END two STOP", "STOP", "END") == "one "
    assert cut("one EN", "END") == "one EN"
    assert cut("a\nb", "\n") == "a"


def test_thinking_that_uses_up_the_limit_is_an_error(muse):
    for stream in (True, False):
        with pytest.raises(OllamaError, match="token limit while thinking"):
            text(MuseClient(options={"num_predict": 16}).generate("hi", stream=stream))


def test_server_errors_are_passed_on(muse, monkeypatch):
    with pytest.raises(OllamaError, match="prompt over the limit"):
        text(MuseClient().generate("too long"))
    monkeypatch.setenv("AGENT_REASONING_MUSE_URL", "http://127.0.0.1:9/v1")
    with pytest.raises(OllamaError, match="Could not reach the 'muse-glimmer' server"):
        text(MuseClient().generate("hi"))


def test_interceptor_picks_the_server_by_model_name(muse):
    client = ReasoningInterceptor(host="http://127.0.0.1:9")
    assert "42" in client.generate("muse-glimmer+cot", "hi")["response"]
    assert "42" in client.chat("muse-glimmer", USER)["message"]["content"]
    with pytest.raises(OllamaError, match="127.0.0.1:9"):
        client.generate("qwen:4b+cot", "hi")
    from agent_reasoning.agents import AGENT_MAP

    for strategy in AGENT_MAP.values():
        assert isinstance(strategy(model="muse-glimmer").client, MuseClient)
        assert type(strategy(model="qwen:4b").client) is OllamaClient


def test_address(monkeypatch):
    monkeypatch.delenv("AGENT_REASONING_MUSE_URL")
    monkeypatch.setattr("agent_reasoning.config.load_config", dict)
    assert get_muse_url() == MUSE_URL
    config = {"muse": {"url": "http://gpu:8020/v1/"}}
    monkeypatch.setattr("agent_reasoning.config.load_config", lambda: config)
    assert get_muse_url() == "http://gpu:8020/v1"


def test_gateway_lists_it_while_its_server_runs(http, monkeypatch):
    def names():
        return [m["id"] for m in http.get("/v1/models").json()["data"]]

    assert names()[0] == "muse-glimmer" and "muse-glimmer+tot" in names()
    monkeypatch.setattr(server, "_installed_models", lambda: [{"name": "qwen:4b"}])
    tags = [m["name"] for m in http.get("/api/tags").json()["models"]]
    assert tags[0] == "qwen:4b" and "muse-glimmer" in tags
    monkeypatch.setenv("AGENT_REASONING_MUSE_URL", "http://127.0.0.1:9/v1")
    assert names()[0] == "qwen:4b" and "muse-glimmer" not in names()


@pytest.mark.parametrize("model", ["muse-glimmer", "muse-glimmer+cot"])
def test_gateway_answers_on_every_chat_route(http, model):
    request = {"model": model, "messages": USER, "prompt": "hi", "stream": False}
    generated = http.post("/api/generate", json=request).json()
    chat = http.post("/api/chat", json=request).json()
    openai = http.post("/v1/chat/completions", json=request).json()
    for body, answer in [
        (generated, generated["response"]),
        (chat, chat["message"]["content"]),
        (openai, openai["choices"][0]["message"]["content"]),
    ]:
        assert body.get("model", model) == model and "42" in answer and "hm" not in answer
    streamed = http.post("/v1/chat/completions", json={**request, "stream": True}).text
    events = [e.removeprefix("data: ") for e in streamed.strip().split("\n\n")]
    assert events[-1] == "[DONE]"
    choices = [c for e in events[:-1] for c in json.loads(e)["choices"]]
    assert "42" in text(c["delta"].get("content") or "" for c in choices)


def test_bare_openai_chat_keeps_the_request(http, muse):
    request = {"model": "muse-glimmer", "messages": USER, "tools": TOOLS, "max_tokens": None}
    reply = http.post("/v1/chat/completions", json=request).json()
    assert reply["choices"][0]["message"]["tool_calls"] == CALL
    assert muse[0]["tools"] == TOOLS and muse[0]["max_tokens"] == 8192
    streamed = http.post("/v1/chat/completions", json={**request, "stream": True}).text
    assert "tool_calls" in streamed and "error" not in streamed
    http.post(
        "/v1/chat/completions",
        json={"model": "muse-glimmer", "messages": USER, "max_completion_tokens": 900}
        | {"reasoning_effort": "medium", "max_tokens": 900},
    )
    assert (muse[-1]["max_tokens"], muse[-1]["reasoning_effort"]) == (900, "medium")


@pytest.mark.parametrize("model", ["muse-glimmer", "muse-glimmer+cot"])
def test_gateway_says_when_thinking_used_up_the_limit(http, model):
    chat = {"model": model, "messages": USER, "max_tokens": 16}
    refused = http.post("/v1/chat/completions", json=chat)
    assert refused.status_code == 502 and "token limit" in refused.json()["error"]
    streamed = http.post("/v1/chat/completions", json={**chat, "stream": True}).text
    assert "token limit" in streamed and streamed.endswith("data: [DONE]\n\n")
    generate = {"model": model, "prompt": "hi", "options": {"num_predict": 16}}
    last = http.post("/api/generate", json=generate).text.splitlines()[-1]
    assert "token limit" in json.loads(last)["error"]


def test_what_it_cannot_do_is_refused(http, muse):
    picture = [{"type": "image_url", "image_url": {"url": "x"}}]
    for path, body in [
        ("/v1/chat/completions", {"messages": [{"role": "user", "content": picture}]}),
        ("/api/chat", {"messages": USER, "tools": TOOLS}),
        ("/api/generate", {"prompt": "hi", "images": ["aGk="]}),
        ("/api/embed", {"input": "hi"}),
        ("/api/pull", {}),
    ]:
        refused = http.post(path, json={"model": "muse-glimmer", **body})
        assert refused.status_code == 400 and "muse-glimmer" in refused.json()["error"]
    assert not muse


def test_ollama_command_can_run_it(http, muse):
    for model in ("muse-glimmer", "muse-glimmer+cot"):
        shown = http.post("/api/show", json={"model": model}).json()
        assert shown["capabilities"] == ["completion"]
        assert http.post("/api/generate", json={"model": model}).json()["done"] is True
        assert http.get(f"/v1/models/{model}").json()["id"] == model
    assert not muse

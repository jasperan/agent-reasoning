"""The gateway must look like Ollama (and OpenAI) to an unmodified client."""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
from fastapi.testclient import TestClient  # noqa: E402

from agent_reasoning import client as client_module  # noqa: E402
from agent_reasoning import server  # noqa: E402
from agent_reasoning.interceptor import (  # noqa: E402
    ReasoningInterceptor,
    UnknownStrategyError,
)

USER = [{"role": "user", "content": "hi"}]


@pytest.fixture
def ollama(monkeypatch):
    """A loopback Ollama that records requests; yields ``(url, requests)``."""
    seen = []

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

        def reply(self, body, status=200):
            data = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            seen.append((self.path, None))
            self.reply({"models": [{"name": "qwen:4b", "size": 1}]})

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen.append((self.path, body))
            if self.path == "/api/show":
                self.reply({"details": {}, "capabilities": ["completion", "tools", "thinking"]})
            elif body.get("model") == "missing":
                self.reply({"error": "model 'missing' not found"}, 404)
            elif self.path == "/api/generate":
                usage = {"prompt_eval_count": 3, "eval_count": 5}
                self.reply({"response": "Final Answer: 42", "done": True, **usage})
            else:
                self.reply({"upstream": self.path})

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.01}).start()
    url = f"http://127.0.0.1:{httpd.server_port}"
    monkeypatch.setattr(client_module, "_SESSION", None)
    monkeypatch.setattr(server, "get_ollama_host", lambda: url)
    monkeypatch.setattr("agent_reasoning.config.get_ollama_host", lambda: url)
    yield url, seen
    client_module._get_session().close()
    httpd.shutdown()
    httpd.server_close()


@pytest.fixture
def http(ollama):
    return TestClient(server.app)


def test_chat_returns_only_the_answer_as_content(http):
    body = http.post(
        "/api/chat", json={"model": "qwen:4b+consistency", "messages": USER, "stream": False}
    ).json()
    assert body["message"]["content"] == "42"
    assert "Majority" in body["message"]["thinking"]
    assert body["done"] is True
    assert (body["prompt_eval_count"], body["eval_count"]) == (15, 25)


def test_chat_stream_content_adds_up_to_the_answer(http):
    text = http.post("/api/chat", json={"model": "qwen:4b+tot", "messages": USER}).text
    lines = [json.loads(line) for line in text.splitlines()]
    assert "".join(x["message"]["content"] for x in lines) == "Final Answer: 42"
    assert "Exploring" in "".join(x["message"].get("thinking", "") for x in lines)
    assert [x["done"] for x in lines].count(True) == 1 and lines[-1]["done"]


def test_generate_honours_stream_false_and_trace(http):
    request = {"model": "qwen:4b+cot", "prompt": "hi"}
    single = http.post("/api/generate", json={**request, "stream": False})
    assert single.json()["response"] == "Final Answer: 42"
    traced = http.post("/api/generate", json={**request, "trace": True}).text.splitlines()
    assert "".join(json.loads(x)["response"] for x in traced).startswith("Reasoning:")


def test_openai_chat(http, ollama):
    request = {
        "model": "qwen:4b+cot",
        "messages": [{"role": "system", "content": "Be brief"}, *USER],
        "max_tokens": 9,
        "stop": "END",
    }
    body = http.post("/v1/chat/completions", json=request).json()
    assert body["choices"][0]["message"]["content"] == "Final Answer: 42"
    assert body["usage"] == {"prompt_tokens": 3, "completion_tokens": 5, "total_tokens": 8}
    sent = ollama[1][-1][1]
    assert sent["system"] == "Be brief"
    assert sent["options"]["num_predict"] == 9 and sent["options"]["stop"] == ["END"]

    events = http.post("/v1/chat/completions", json={**request, "stream": True}).text
    frames = [e.removeprefix("data: ") for e in events.strip().split("\n\n")]
    assert frames[-1] == "[DONE]"
    deltas = [json.loads(f)["choices"][0]["delta"] for f in frames[:-1]]
    assert "".join(d.get("content", "") for d in deltas) == "Final Answer: 42"


def test_bare_model_is_forwarded_untouched(http, ollama):
    request = {
        "model": "qwen:4b",
        "messages": USER,
        "tools": [{"type": "function"}],
        "format": "json",
    }
    for path in ("/api/chat", "/v1/chat/completions"):
        assert http.post(path, json=request).json() == {"upstream": path}
        assert ollama[1][-1] == (path, request)


OTHER_USES = [
    "/api/embed",
    "/api/embeddings",
    "/v1/embeddings",
    "/v1/completions",
    "/v1/responses",
    "/v1/messages",
]


@pytest.mark.parametrize("path", OTHER_USES)
def test_other_ways_to_use_a_model_are_forwarded(http, ollama, path):
    body = {"model": "qwen:4b", "input": "hi", "extra": [1]}
    assert http.post(path, json=body).json() == {"upstream": path}
    assert ollama[1] == [(path, body)]
    refused = http.post(path, json={**body, "model": "qwen:4b+cot"})
    assert refused.status_code == 400 and "/api/chat" in refused.json()["error"]
    assert len(ollama[1]) == 1


def test_one_model_by_name(http, ollama):
    assert "id" not in http.get("/v1/models/qwen:4b").json()
    assert http.get("/v1/models/qwen:4b+cot").json()["id"] == "qwen:4b+cot"
    assert [path for path, _ in ollama[1]] == ["/v1/models/qwen%3A4b"] * 2


def test_what_is_not_served_says_where_to_ask(http):
    response = http.request("DELETE", "/api/delete", json={"model": "qwen:4b"})
    assert response.status_code == 404
    assert response.json()["error"].endswith("send the request to Ollama itself.")
    assert "Ollama" not in http.get("/nothing").json()["error"]


@pytest.mark.parametrize("path", ["/api/generate", "/api/generate_structured", "/api/debug/start"])
@pytest.mark.parametrize(
    "model, parameters, error",
    [
        ("consistency", {"samples": "many"}, "'samples' must be a whole number, 1 or more, not"),
        ("consistency", {"samples": 0}, "'samples' must be a whole number"),
        ("consistency", {"samples": 2.5}, "not 2.5"),
        ("consistency", {"samples": True}, "not true"),
        ("consistency", {"samples": None}, "not null"),
        ("consistency", {"sample": 3}, "no setting 'sample'. It has: max_calls, samples."),
        ("refinement", {"score_threshold": "high"}, "must be a number"),
        ("cot", {"max_calls": "two"}, "'max_calls' must be a whole number"),
        ("cot", {"base_url": "http://evil.example"}, "no setting 'base_url'"),
        ("cot", {"_debug_event": 1}, "no setting '_debug_event'"),
        ("cot", [1], "parameters"),
    ],
)
def test_wrong_settings_are_refused(http, ollama, path, model, parameters, error):
    body = {"model": f"qwen:4b+{model}", "prompt": "hi", "parameters": parameters}
    response = http.post(path, json=body)
    assert response.status_code == 400 and error in response.json()["error"]
    assert not ollama[1] and not server.debug_sessions


def test_every_listed_setting_is_accepted(http):
    for agent in http.get("/api/agents").json()["agents"]:
        settings = {name: about["default"] for name, about in agent["parameters"].items()}
        assert server._settings(agent["id"]) == settings
        server._check_settings(agent["id"], {**settings, "max_calls": 5})
    server._check_settings("refinement", {"score_threshold": 1})


@pytest.mark.parametrize(
    "extra, error",
    [
        ({"samples": 3}, "Put the setting 'samples' inside 'parameters'"),
        ({"max_calls": 3}, "inside 'parameters'"),
        ({"images": ["aGk="]}, "do not read images"),
        ({"format": "json"}, "do not follow a format"),
    ],
)
def test_what_a_strategy_would_leave_out_is_refused(http, ollama, extra, error):
    body = {"model": "qwen:4b+consistency", "prompt": "hi", **extra}
    response = http.post("/api/generate", json=body)
    assert response.status_code == 400 and error in response.json()["error"]
    assert not ollama[1]


def test_refused_parts_of_a_chat(http, ollama):
    picture = [{"type": "text", "text": "hi"}, {"type": "image_url", "image_url": {"url": "x"}}]
    for path, extra in [
        ("/api/chat", {"messages": [{"role": "user", "content": "hi", "images": ["aGk="]}]}),
        ("/v1/chat/completions", {"messages": [{"role": "user", "content": picture}]}),
        ("/v1/chat/completions", {"response_format": {"type": "json_object"}}),
    ]:
        body = {"model": "qwen:4b+cot", "messages": USER, **extra}
        assert http.post(path, json=body).status_code == 400
        assert http.post(path, json={**body, "model": "qwen:4b"}).status_code == 200
    plain = {
        "response_format": {"type": "text"},
        "messages": [{"role": "user", "content": picture[:1]}],
    }
    body = {"model": "qwen:4b+cot", **plain}
    assert http.post("/v1/chat/completions", json=body).status_code == 200


def test_bad_requests_say_what_is_wrong(http):
    for path in ("/api/chat", "/api/generate_structured", "/api/debug/start", "/api/embed"):
        response = http.post(path, content="{oops")
        assert response.status_code == 400 and "not valid JSON" in response.json()["error"]
    assert http.post("/api/chat", json={"model": "m"}).json() == {
        "error": "messages: Field required"
    }
    settings_without_strategy = {"model": "qwen:4b", "prompt": "hi", "parameters": {"samples": 3}}
    response = http.post("/api/generate", json=settings_without_strategy)
    assert response.status_code == 400 and "no '+strategy'" in response.json()["error"]


@pytest.mark.parametrize("origin, status", [(None, 200), ("https://evil.example", 422)])
def test_json_without_content_type_is_accepted_except_from_browsers(http, origin, status):
    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    if origin:
        headers["Origin"] = origin
    body = json.dumps({"model": "qwen:4b+cot", "messages": USER, "stream": False})
    assert http.post("/api/chat", content=body, headers=headers).status_code == status


def test_ollama_command_can_connect(http):
    # "ollama list", "run", "show", "ps" and "stop" all start with HEAD /.
    for method in ("HEAD", "GET"):
        assert http.request(method, "/").status_code == 200


def test_empty_prompt_loads_the_model_without_running_the_strategy(http, ollama):
    # "ollama run" sends this to load a model, and "ollama stop" to unload it.
    body = {"model": "qwen:4b+tot", "prompt": "", "keep_alive": "0s"}
    assert http.post("/api/generate", json=body).status_code == 200
    assert ollama[1] == [("/api/generate", {**body, "model": "qwen:4b"})]
    assert http.post("/api/generate", json={"model": "qwen:4b+typo"}).status_code == 400


def test_strategies_do_not_offer_the_models_own_thinking(http):
    # "ollama run" sends "think": true for every model that lists it.
    def capabilities(name, key="model"):
        return http.post("/api/show", json={key: name}).json()["capabilities"]

    assert "thinking" in capabilities("qwen:4b")
    assert capabilities("qwen:4b+cot") == capabilities("qwen:4b+cot", "name") == ["completion"]
    listed = http.get("/api/tags").json()["models"]
    assert all(m["capabilities"] == ["completion"] for m in listed if "+" in m["name"])


def test_pull_drops_the_strategy(http, ollama):
    http.post("/api/pull", json={"model": "", "name": "qwen:4b+cot"})
    assert ollama[1][-1] == ("/api/pull", {"model": "", "name": "qwen:4b"})


EVERY_ROUTE = [
    (method, route.path) for route in server.app.routes for method in sorted(route.methods)
]


@pytest.mark.parametrize("method, path", EVERY_ROUTE)
def test_no_route_serves_a_website(http, ollama, method, path):
    body = json.dumps({"model": "qwen:4b+cot", "prompt": "hi", "messages": USER, "input": "hi"})
    page = {"Origin": "https://evil.example"}
    json_type = {"Content-Type": "application/json"}

    def status(**headers):
        content = None if method in ("GET", "HEAD") else body
        return http.request(method, path, content=content, headers=headers).status_code

    # A domain that resolves to this machine.
    assert status(Host="evil.example:8080", **json_type) == 403
    if method in ("GET", "HEAD"):
        return
    # What a page can send without asking for permission.
    assert status(**page, **{"Content-Type": "text/plain"}) == 422
    assert status(**page, **{"Content-Type": "text/plain; application/json"}) == 422
    assert status(**page) == 422
    assert status(**{"Sec-Fetch-Site": "cross-site", "Content-Type": "text/plain"}) == 422
    assert not ollama[1] and not server.debug_sessions
    # Asking for permission never succeeds.
    preflight = http.options(path, headers={**page, "Access-Control-Request-Method": method})
    assert "access-control-allow-origin" not in preflight.headers


@pytest.mark.parametrize(
    "host, allowed",
    [
        ("localhost:8080", True),
        ("LOCALHOST", True),
        ("app.localhost:8080", True),
        ("127.0.0.1:8080", True),
        ("[::1]:8080", True),
        ("192.168.1.20:8080", True),
        ("gateway:8080", True),  # a container or a machine on the local network
        ("host.docker.internal:8080", True),
        ("box.example.org:8080", True),  # chosen below
        ("other.example.org:8080", False),
        ("localhost.evil.example", False),
        ("127.0.0.1.evil.example", False),
        ("evil.example.", False),
        ("localhost@evil.example", False),
        ("[", False),
    ],
)
def test_host_names(http, monkeypatch, host, allowed):
    monkeypatch.setattr(server.app.state, "own_host", "Box.example.org", raising=False)
    status = http.get("/", headers={"Host": host}).status_code
    assert status == (200 if allowed else 403)


def test_discovery(http, ollama):
    names = [m["name"] for m in http.get("/api/tags").json()["models"]]
    assert names[0] == "qwen:4b" and "qwen:4b+mcts" in names
    assert "qwen:4b+cot" in [m["id"] for m in http.get("/v1/models").json()["data"]]
    http.post("/api/show", json={"model": "qwen:4b+cot"})
    assert ollama[1][-1] == ("/api/show", {"model": "qwen:4b"})


@pytest.mark.parametrize(
    "path, body, status",
    [
        ("/api/chat", {"model": "qwen:4b+typo", "messages": USER}, 400),
        ("/api/generate_structured", {"model": "qwen:4b+typo", "prompt": "hi"}, 400),
        ("/api/chat", {"model": "qwen:4b+cot", "messages": []}, 400),
        ("/api/chat", {"model": "qwen:4b+cot", "messages": USER, "tools": [{}]}, 400),
        ("/api/chat", {"model": "missing+cot", "messages": USER, "stream": False}, 502),
    ],
)
def test_errors_are_reported(http, path, body, status):
    response = http.post(path, json=body)
    assert response.status_code == status
    assert response.json()["error"]


def test_stream_error_is_not_an_answer(http):
    text = http.post("/api/chat", json={"model": "missing+standard", "messages": USER}).text
    (line,) = [json.loads(x) for x in text.splitlines()]
    assert "not found" in line["error"] and "message" not in line


def test_interceptor_forwards_host_system_and_options(ollama, monkeypatch):
    url, seen = ollama
    monkeypatch.setattr("agent_reasoning.config.get_ollama_host", lambda: "http://127.0.0.1:1")
    client = ReasoningInterceptor(host=url)
    client.generate("qwen:4b+cot", "hi", system="SYS", options={"temperature": 0.1})
    assert seen[-1][1]["system"] == "SYS"
    assert seen[-1][1]["options"]["temperature"] == 0.1


def test_interceptor_chat_keeps_history_and_rejects_typos(ollama):
    url, seen = ollama
    client = ReasoningInterceptor(host=url)
    history = [
        *USER,
        {"role": "assistant", "content": "hello"},
        {"role": "user", "content": "why?"},
    ]
    assert client.chat("qwen:4b+standard", history)["message"]["content"] == "Final Answer: 42"
    prompt = seen[-1][1]["prompt"]
    assert "USER: hi\nASSISTANT: hello" in prompt and "why?" in prompt
    with pytest.raises(UnknownStrategyError):
        client.generate("qwen:4b+typo", "hi")

"""Debug sessions and parameter filtering of the gateway (needs the server extra)."""

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
from fastapi.testclient import TestClient  # noqa: E402

from agent_reasoning import server  # noqa: E402
from agent_reasoning.agents.base import BaseAgent  # noqa: E402


class _FakeAgent(BaseAgent):
    def stream(self, prompt):
        yield "hi"


def test_finished_debug_sessions_are_dropped(monkeypatch):
    monkeypatch.setitem(server.AGENT_MAP, "standard", _FakeAgent)
    client = TestClient(server.app)
    sid = client.post("/api/debug/start", json={"model": "m", "prompt": "q"}).json()["session_id"]
    while not client.post("/api/debug/step", json={"session_id": sid}).json()["done"]:
        pass
    assert sid not in server.debug_sessions


def test_agent_params_strip_reserved_and_internal_keys():
    params = {"base_url": "http://x", "model": "x", "_debug_event": 1, "max_calls": 3}
    assert server._agent_params(params) == {"max_calls": 3}
    assert server._agent_params("nope") == {}

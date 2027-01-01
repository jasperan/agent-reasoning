"""The searches of ``+react``, against replies recorded from both sites on 2027-01-01."""

from pathlib import Path

import pytest
import requests

from agent_reasoning.agents.react import ReActAgent

RECORDED = Path(__file__).parent / "recorded"
WIKIPEDIA = "https://en.wikipedia.org/w/api.php"
DUCKDUCKGO = "https://html.duckduckgo.com/html/"


@pytest.fixture
def web(monkeypatch):
    """Serve ``web.replies[url] = (status, file name) or exception``; ``web.sent`` lists requests."""

    class Web:
        replies = {}
        sent = []

    web = Web()
    web.replies, web.sent = {}, []

    def request(method, url, headers, timeout, **kwargs):
        web.sent.append((url, headers, kwargs))
        reply = web.replies[url]
        if isinstance(reply, Exception):
            raise reply
        response = requests.Response()
        response.status_code = reply[0]
        response.encoding = "utf-8"
        response._content = (RECORDED / reply[1]).read_bytes() if reply[1] else b"<html></html>"
        return response

    monkeypatch.setattr(requests, "request", request)
    return web


@pytest.fixture
def tool():
    return ReActAgent().perform_tool_call


def test_wikipedia_results(web, tool):
    web.replies[WIKIPEDIA] = (200, "wikipedia-results.json")
    found = tool("search", "CEO of Google")
    assert found.startswith("[1] Sundar Pichai: Pichai Sundararajan (born June 10, 1972)")
    assert "[2] Google: " in found and "appointed CEO of Google in 2015" in found
    assert "<" not in found and "&quot;" not in found
    (url, headers, _), *_ = web.sent
    # Wikipedia answers 403 to a program that does not name itself.
    assert headers["User-Agent"].startswith("agent-reasoning/")


def test_web_results(web, tool):
    web.replies[DUCKDUCKGO] = (200, "duckduckgo-results.html")
    found = tool("web_search", "current CEO of Google").splitlines()
    assert found[0].startswith("[1] Sundar Pichai - Wikipedia: ")
    assert found[2].startswith(
        "[3] Sundar Pichai | Biography, Google, & Facts | Britannica Money: "
    )
    assert len(found) == 3 and all(len(line.partition(": ")[2]) > 40 for line in found)
    assert len(web.sent) == 1


@pytest.mark.parametrize(
    "reply, reason",
    [
        ((202, "duckduckgo-robot-check.html"), "proof that a person is searching"),
        ((503, None), "HTTP error 503"),
        ((200, None), "cannot read"),
        (requests.ConnectTimeout(), "did not answer in time"),
        (requests.ConnectionError(), "could not connect"),
    ],
)
def test_a_failed_web_search_says_so_and_asks_wikipedia(web, tool, reply, reason):
    web.replies = {DUCKDUCKGO: reply, WIKIPEDIA: (200, "wikipedia-results.json")}
    found = tool("web_search", "CEO of Google")
    assert found.startswith("The web search failed: ") and reason in found.splitlines()[0]
    assert "Wikipedia was searched instead:\n[1] Sundar Pichai: " in found

    web.replies[WIKIPEDIA] = (403, None)
    found = tool("web_search", "CEO of Google")
    assert reason in found and found.endswith("Wikipedia answered with HTTP error 403.")


@pytest.mark.parametrize(
    "reply, expected",
    [
        ((200, "wikipedia-nothing.json"), "No results found."),
        ((403, None), "The Wikipedia search failed: Wikipedia answered with HTTP error 403."),
        ((200, None), "The Wikipedia search failed: Wikipedia sent a reply this program cannot"),
        ((200, "wikipedia-error.json"), "The Wikipedia search failed: Wikipedia refused it: The"),
    ],
)
def test_finding_nothing_is_not_the_same_as_failing(web, tool, reply, expected):
    web.replies[WIKIPEDIA] = reply
    for query in ("zxqv blorptang nonsenseword", "2026", "python", "france"):
        assert tool("search", query).startswith(expected)

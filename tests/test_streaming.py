"""Tests for the streaming helpers used by the gateway servers."""

import asyncio
import json
import threading

from agent_reasoning.streaming import (
    UPDATE_BATCH_CHARS,
    bridge_lines,
    coalesce_structured_lines,
)
from agent_reasoning.visualization.models import ChainStep, StreamEvent, VotingSample


def _events():
    return [
        StreamEvent(event_type="query", data="q"),
        StreamEvent(event_type="text", data="a"),
        StreamEvent(event_type="sample", data=VotingSample(id=1, reasoning="")),
        StreamEvent(event_type="sample", data=VotingSample(id=1, reasoning="x"), is_update=True),
        StreamEvent(event_type="text", data="b"),
        StreamEvent(event_type="sample", data=VotingSample(id=1, reasoning="xy"), is_update=True),
        StreamEvent(event_type="sample", data=VotingSample(id=1, reasoning="xyz"), is_update=True),
        StreamEvent(event_type="final", data="done"),
    ]


def test_coalesce_keeps_text_and_final_state():
    out = [json.loads(line) for line in coalesce_structured_lines(_events())]
    texts = [e["data"] for e in out if e["event_type"] == "text"]
    assert texts == ["a", "b"]
    # The final state of the sample (last emitted event for id=1) is the full text.
    samples = [e for e in out if e["event_type"] == "sample"]
    assert samples[0]["is_update"] is False
    assert samples[-1]["data"]["reasoning"] == "xyz"
    assert samples[-1]["data"]["status"] == "pending"
    assert out[-1] == {"event_type": "final", "data": "done", "is_update": False}


def test_coalesce_emits_updates_once_threshold_grown():
    chunk = "y" * (UPDATE_BATCH_CHARS // 2)
    events = [StreamEvent(event_type="sample", data=VotingSample(id=1, reasoning=""))]
    text = ""
    for _ in range(6):
        text += chunk
        events.append(
            StreamEvent(
                event_type="sample", data=VotingSample(id=1, reasoning=text), is_update=True
            )
        )
    out = [json.loads(line) for line in coalesce_structured_lines(events)]
    # 6 * half a batch: updates at ~2, ~4, ~6 half-batches -> 3 sent, plus initial.
    assert 2 <= len(out) <= 4
    assert out[-1]["data"]["reasoning"] == text


def test_coalesce_shows_growth_without_quadratic_payload():
    text, events = "", [StreamEvent(event_type="sample", data=VotingSample(id=1, reasoning=""))]
    for _ in range(4000):
        text += "word "
        events.append(
            StreamEvent(
                event_type="sample", data=VotingSample(id=1, reasoning=text), is_update=True
            )
        )
    lines = list(coalesce_structured_lines(events))
    sizes = [len(json.loads(line)["data"]["reasoning"]) for line in lines]
    assert sizes[1] <= 2 * UPDATE_BATCH_CHARS  # the first words show up right away
    assert sum(map(len, lines)) < 40 * len(text)


def test_coalesce_flushes_pending_when_next_object_starts():
    events = [
        StreamEvent(event_type="chain_step", data=ChainStep(step=1, content="")),
        StreamEvent(event_type="chain_step", data=ChainStep(step=1, content="one"), is_update=True),
        StreamEvent(event_type="chain_step", data=ChainStep(step=2, content="")),
        StreamEvent(event_type="chain_step", data=ChainStep(step=2, content="two"), is_update=True),
        StreamEvent(event_type="final", data="one two"),
    ]
    out = [json.loads(line) for line in coalesce_structured_lines(events)]
    steps = [
        (e["data"]["step"], e["data"]["content"], e["is_update"])
        for e in out
        if e["event_type"] == "chain_step"
    ]
    # Each step's held update lands before the next step starts; nothing is lost.
    assert steps == [
        (1, "", False),
        (1, "one", True),
        (2, "", False),
        (2, "two", True),
    ]


def test_coalesce_propagates_errors_after_flushing():
    def failing():
        yield StreamEvent(event_type="sample", data=VotingSample(id=1, reasoning=""))
        yield StreamEvent(
            event_type="sample", data=VotingSample(id=1, reasoning="abc"), is_update=True
        )
        raise RuntimeError("boom")

    gen = coalesce_structured_lines(failing())
    first = json.loads(next(gen))
    assert first["event_type"] == "sample"
    flushed = json.loads(next(gen))
    assert flushed["data"]["reasoning"] == "abc"
    try:
        next(gen)
    except RuntimeError as exc:
        assert "boom" in str(exc)
    else:
        raise AssertionError("error was swallowed")


def test_bridge_lines_batches_and_preserves_order():
    async def run():
        def lines():
            for i in range(2000):
                yield f"{i}\n"

        out = []
        async for chunk in bridge_lines(lines()):
            out.append(chunk)
        return "".join(out), len(out)

    joined, chunks = asyncio.run(run())
    assert joined == "".join(f"{i}\n" for i in range(2000))
    assert chunks <= 50  # batched, not one write per line


def test_bridge_lines_closes_generator_on_cancel():
    closed = threading.Event()

    def lines():
        try:
            while True:
                yield "x\n"
        finally:
            closed.set()

    async def run():
        agen = bridge_lines(lines())
        await agen.__anext__()
        await agen.aclose()

    asyncio.run(run())
    # The producer thread closes the generator just after aclose() returns.
    assert closed.wait(5)


def test_bridge_lines_surfaces_producer_error():
    def lines():
        yield "ok\n"
        raise ValueError("upstream failed")

    async def run():
        out = []
        try:
            async for chunk in bridge_lines(lines()):
                out.append(chunk)
        except ValueError as exc:
            return out, str(exc)
        return out, None

    out, err = asyncio.run(run())
    assert "".join(out) == "ok\n"
    assert err == "upstream failed"

"""Streaming helpers shared by the gateway servers.

Two problems with the naive ``StreamingResponse(sync_generator())`` setup:

* Starlette runs a sync generator through ``iterate_in_threadpool``, which
  hops to a worker thread for *every* yielded line (~120us/chunk) and never
  closes the generator when the client disconnects, so the in-flight upstream
  LLM call keeps running to completion. ``bridge_lines`` runs the blocking
  generator in one worker thread per request, hands lines to the event loop
  through a bounded buffer, drains everything ready in one batch, and closes
  the generator (and with it the upstream HTTP response) on disconnect.
* Structured agents re-emit the full accumulated text of an object on every
  token (``is_update=True``), so the NDJSON payload grows quadratically with
  the response length. ``coalesce_structured_lines`` thins those updates on
  the wire: intermediate states are suppressed until an accumulating field
  grew by ``UPDATE_BATCH_CHARS`` or a fixed share of its length, whichever is
  more, so a client can show the object growing and the payload stays linear.
  Every object's final state is always emitted. ``text`` delta events pass
  through untouched.
"""

import asyncio
import json
import threading
from collections import deque

# Emit a cumulative-state update once an object's accumulating fields grew by
# this many characters (about one line) since the last state the client saw, or
# by this fraction of their length once they are long.
UPDATE_BATCH_CHARS = 64
UPDATE_GROWTH = 1 / 32

# event_type -> (identity field, accumulating text fields)
CUMULATIVE_FIELDS = {
    "sample": ("id", ("reasoning",)),
    "chain_step": ("step", ("content",)),
    "iteration": ("iteration", ("draft", "critique", "improvement")),
    "refinement": ("iteration", ("draft", "critique")),
    "debate_round": ("round_num", ("pro_argument", "con_argument")),
    "socratic": ("question_num", ("question", "answer")),
    "analogy": ("step", ("abstract_structure", "solution_transfer")),
    "react_step": ("step", ("thought", "observation")),
    "task": ("id", ("result",)),
}

# Max lines buffered between the producer thread and the event loop. When the
# client reads slower than the upstream writes, the producer blocks here and
# the upstream socket applies backpressure instead of buffering without bound.
BUFFER_LINES = 1024


def coalesce_structured_lines(events):
    """Yield NDJSON lines from ``events`` (StreamEvent), coalescing updates.

    For a cumulative event family the client only needs the latest full state
    of each object. ``is_update`` events are held back until the object's
    accumulating fields grew by a batch; the latest held state is
    flushed when the object completes (non-update), when any non-text,
    non-update event arrives (``final``, ``phase``, ``voting_complete``...),
    and when the stream ends, so the final state of every object is identical
    to the uncoalesced stream.
    """
    pending = {}  # (event_type, id) -> (serialized dict, size)
    sent_size = {}  # (event_type, id) -> size of the last state sent

    def flush_all():
        lines = [json.dumps(d) + "\n" for d, _ in pending.values()]
        pending.clear()
        return lines

    source = iter(events)
    try:
        for event in source:
            spec = CUMULATIVE_FIELDS.get(event.event_type)
            if spec is None:
                if event.event_type != "text":
                    for line in flush_all():
                        yield line
                yield json.dumps(event.to_dict()) + "\n"
                continue

            id_field, fields = spec
            data = event.to_dict()
            payload = data["data"]
            key = (event.event_type, payload.get(id_field))
            size = sum(len(payload.get(f) or "") for f in fields)

            if not event.is_update:
                # A complete state for this object: emit it and drop what was
                # held for it. Other objects' held states are flushed first so
                # they land before this object's next phase starts.
                for other in [k for k in pending if k != key]:
                    yield json.dumps(pending.pop(other)[0]) + "\n"
                pending.pop(key, None)
                sent_size[key] = size
                yield json.dumps(data) + "\n"
                continue

            if size - sent_size.get(key, 0) >= max(UPDATE_BATCH_CHARS, size * UPDATE_GROWTH):
                sent_size[key] = size
                pending.pop(key, None)
                yield json.dumps(data) + "\n"
            else:
                pending[key] = (data, size)
    except Exception:
        # Surface the state reached so far before the caller reports the error.
        for line in flush_all():
            yield line
        raise
    finally:
        close = getattr(source, "close", None)
        if close is not None:
            close()

    for line in flush_all():
        yield line


async def bridge_lines(lines):
    """Yield the strings from a blocking iterator without per-line thread hops.

    The iterator runs in a dedicated daemon thread. All lines ready when the
    event loop resumes are joined into one chunk, so a fast upstream does not
    turn into one write (and one loop wakeup) per token. Closing this async
    generator (client disconnect) stops the producer and closes ``lines``,
    which propagates ``GeneratorExit`` into the agent generator and lets the
    Ollama client close the upstream response.
    """
    loop = asyncio.get_running_loop()
    cond = threading.Condition()
    buf = deque()
    state = {"done": False, "closed": False}
    error = []
    wake = asyncio.Event()

    def notify():
        try:
            loop.call_soon_threadsafe(wake.set)
        except RuntimeError:
            pass  # event loop already shut down

    def produce():
        try:
            for line in lines:
                with cond:
                    while len(buf) >= BUFFER_LINES and not state["closed"]:
                        cond.wait()
                    if state["closed"]:
                        break
                    was_empty = not buf
                    buf.append(line)
                # One wakeup is enough while the buffer is non-empty: the loop
                # drains everything ready before waiting again.
                if was_empty:
                    notify()
        except BaseException as exc:  # pragma: no cover - defensive
            error.append(exc)
        finally:
            with cond:
                state["done"] = True
            notify()
            close = getattr(lines, "close", None)
            if close is not None:
                try:
                    close()
                except Exception:
                    pass

    threading.Thread(target=produce, daemon=True).start()

    try:
        while True:
            with cond:
                batch = []
                while buf:
                    batch.append(buf.popleft())
                if batch:
                    cond.notify_all()
                done = state["done"] and not buf
            if batch:
                yield "".join(batch)
                continue
            if done:
                if error:
                    raise error[0]
                return
            wake.clear()
            with cond:
                if buf or state["done"]:
                    continue
            await wake.wait()
    finally:
        with cond:
            state["closed"] = True
            cond.notify_all()


_RESPONSE_CLASS = None


def line_stream_response(lines, media_type="application/x-ndjson"):
    """Build a StreamingResponse over ``bridge_lines(lines)``.

    Starlette cancels the streaming task on disconnect but leaves the async
    generator suspended until it is garbage collected; the response closes its
    body iterator when the request ends so the producer thread stops promptly
    and releases the upstream call. FastAPI is imported lazily so the library
    itself has no web-framework dependency.
    """
    global _RESPONSE_CLASS
    if _RESPONSE_CLASS is None:
        from fastapi.responses import StreamingResponse

        class _LineStreamResponse(StreamingResponse):
            async def __call__(self, scope, receive, send):
                try:
                    await super().__call__(scope, receive, send)
                finally:
                    aclose = getattr(self.body_iterator, "aclose", None)
                    if aclose is not None:
                        try:
                            await aclose()
                        except RuntimeError:
                            pass  # already running/finished

        _RESPONSE_CLASS = _LineStreamResponse
    return _RESPONSE_CLASS(bridge_lines(lines), media_type=media_type)

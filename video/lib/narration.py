"""NarratedScene: scenes whose pacing is driven by the TTS manifest.

    class S01_Foo(NarratedScene):
        def construct(self):
            with self.beat("b01") as b:
                self.play(FadeIn(x), run_time=b.until("fact"))   # sync to a [[mark]]
                b.play(Write(y), until="card")                    # same, shorter
                b.wait_until("card")
                self.play(Indicate(z), run_time=0.8)
            self.silence(1.0)

Scene time == audio time as long as every animation is accounted for inside a
beat; the beat context manager pads with a wait up to audio end + tail.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from manim import Scene, config

__all__ = ["NarratedScene", "Beat", "load_manifest", "BUILD_DIR"]

BUILD_DIR = Path(__file__).resolve().parents[1] / "build"
AUDIO_DIR = BUILD_DIR / "audio"
TIMING_DIR = BUILD_DIR / "timing"

_manifest_cache: dict = {}


def load_manifest() -> dict:
    p = AUDIO_DIR / "manifest.json"
    if not p.exists():
        raise FileNotFoundError(
            f"{p} not found - run `tts.py --script <script>` (from video/) before rendering.")
    mt = p.stat().st_mtime
    if _manifest_cache.get("mtime") != mt:
        _manifest_cache["data"] = json.loads(p.read_text(encoding="utf-8"))
        _manifest_cache["mtime"] = mt
    return _manifest_cache["data"]


def _norm(w: str) -> str:
    return re.sub(r"[^\w]", "", w.lower())


class Beat:
    """One narrated beat. Times are in seconds. `start` is scene time.

    Attributes: id, duration, start, text, marks (dict name->offset), words.
    """

    def __init__(self, scene: "NarratedScene", beat_id: str, info: dict, start: float, tail: float):
        self.scene, self.id, self.info = scene, beat_id, info
        self.duration: float = info["duration"]
        self.start: float = start
        self.tail = tail
        self.marks: dict = info.get("marks", {})
        self.words: list = info.get("words", [])
        self.text: str = info.get("text", "")

    # --- clocks
    @property
    def end(self) -> float:
        """Scene time at which the narration of this beat ends."""
        return self.start + self.duration

    def elapsed(self) -> float:
        """Seconds since the beat started."""
        return max(0.0, self.scene.renderer.time - self.start)

    def remaining(self) -> float:
        """Seconds of narration left (>= 0)."""
        return max(0.0, self.duration - self.elapsed())

    # --- marks
    def mark(self, name: str) -> float:
        """Offset in seconds from beat start of [[name]]."""
        if name not in self.marks:
            raise KeyError(f"Beat {self.scene.SCENE_ID}/{self.id}: mark {name!r} not in manifest. "
                           f"Available marks: {sorted(self.marks)}. (Re-run tts.py after editing script?)")
        return float(self.marks[name])

    def until(self, name: str) -> float:
        """Seconds from *now* until [[name]] (clamped to >= 0)."""
        return max(0.0, self.mark(name) - self.elapsed())

    def wait_until(self, name: str) -> None:
        """Hold the current frame until [[name]]."""
        self.scene._wait_safe(self.until(name))

    # --- words
    def at_word(self, word: str, occurrence: int = 1) -> float:
        """Offset (s) of the n-th spoken occurrence of `word` (case-insens., punctuation
        stripped). Matches the spoken word ("sequel") or the original script text of a
        pronunciation rewrite ("SQL", "SQL/JSON", "26ai", "MongoDB")."""
        target, n = _norm(word), 0
        for w in self.words:
            spoken, start = w[0], w[1]
            orig = w[3] if len(w) > 3 else ""
            if _norm(spoken) == target or (orig and _norm(orig) == target):
                n += 1
                if n == occurrence:
                    return float(start)
        spoken_words = [w[0] for w in self.words]
        raise KeyError(f"Beat {self.scene.SCENE_ID}/{self.id}: occurrence {occurrence} of word "
                       f"{word!r} not found. Spoken words: {spoken_words}")

    def until_word(self, word: str, occurrence: int = 1) -> float:
        """Seconds from now until the n-th occurrence of `word` (>= 0)."""
        return max(0.0, self.at_word(word, occurrence) - self.elapsed())

    # --- convenience
    def play(self, *anims, until: str | None = None, run_time: float | None = None, **kw):
        """scene.play(...) with run_time = time until mark `until` (min 0.2 s)."""
        if until is not None:
            run_time = max(0.2, self.until(until))
        if run_time is not None:
            kw["run_time"] = run_time
        return self.scene.play(*anims, **kw)

    def wait(self, seconds: float) -> None:
        self.scene._wait_safe(seconds)


class _BeatCtx:
    def __init__(self, scene, beat_id, tail):
        self.scene, self.beat_id, self.tail = scene, beat_id, tail
        self.b: Beat | None = None

    def __enter__(self) -> Beat:
        sc = self.scene
        beats = sc._scene_manifest()["beats"]
        if self.beat_id not in beats:
            raise KeyError(f"{sc.SCENE_ID}: beat {self.beat_id!r} not in manifest. "
                           f"Available beats: {sorted(beats)}")
        info = beats[self.beat_id]
        start = sc.renderer.time
        self.b = Beat(sc, self.beat_id, info, start, self.tail)
        sc.add_sound(str(AUDIO_DIR / info["wav"]))
        sc._beats.append({"id": self.beat_id, "start": round(start, 3),
                          "duration": round(info["duration"], 3)})
        return self.b

    def __exit__(self, et, ev, tb):
        if et is not None:
            return False
        b = self.b
        self.scene._wait_safe(b.start + b.duration + self.tail - self.scene.renderer.time)
        return False


class NarratedScene(Scene):
    """Scene driven by the narration manifest. Set SCENE_ID (defaults to class name)."""

    SCENE_ID: str | None = None

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        if self.SCENE_ID is None:
            self.SCENE_ID = type(self).__name__
        self._beats: list = []

    # --- internals
    def _scene_manifest(self) -> dict:
        m = load_manifest()
        if self.SCENE_ID not in m["scenes"]:
            raise KeyError(f"Scene {self.SCENE_ID!r} not in manifest. Available: {sorted(m['scenes'])}")
        return m["scenes"][self.SCENE_ID]

    def _wait_safe(self, seconds: float) -> None:
        """wait() that never receives <= 1 frame (Manim warns / mis-times those)."""
        if seconds > 1.5 / config.frame_rate:
            self.wait(seconds)

    # --- public API
    def beat(self, beat_id: str, tail: float = 0.35) -> _BeatCtx:
        """Context manager: plays beat audio now; on exit waits until audio end + tail."""
        return _BeatCtx(self, beat_id, tail)

    def silence(self, seconds: float) -> None:
        """Intentional silent hold."""
        self._wait_safe(seconds)

    def tear_down(self) -> None:
        super().tear_down()
        TIMING_DIR.mkdir(parents=True, exist_ok=True)
        out = {"scene": self.SCENE_ID, "beats": self._beats,
               "total": round(self.renderer.time, 3)}
        (TIMING_DIR / f"{self.SCENE_ID}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")

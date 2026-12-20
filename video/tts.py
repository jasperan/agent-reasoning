"""Kokoro-82M narration synthesis with word/mark timings.

    python tts.py [--script script.py] [--only S00_ColdOpen,S01_X] [--force]

Reads VOICE, SPEED, SCENES from the script, synthesizes one WAV per beat into
build/audio/<SCENE_ID>/<beat>.wav and merges build/audio/manifest.json.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
AUDIO_DIR = HERE / "build" / "audio"
CACHE_DIR = AUDIO_DIR / "_cache"
MANIFEST = AUDIO_DIR / "manifest.json"
SR = 24000
KEEP_SIL = 0.06
MARK_RE = re.compile(r"\[\[([A-Za-z0-9_\-]+)\]\]")

# --------------------------------------------------------------------------
# Pronunciation map (TTS only; subtitles keep the original text).
# Order matters: longer / more specific patterns first. Project-specific terms go in
# the script's PRONUNCIATIONS list of (regex_str, replacement); those are applied BEFORE
# these defaults, and on overlapping matches the earlier entry wins. A replacement may
# use misaki inline phonemes "[word](/phonemes/)", which keep the token text intact for
# mark alignment.
# --------------------------------------------------------------------------
DEFAULT_PRONUNCIATIONS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"SQL/JSON"), "sequel JSON"),
    (re.compile(r"SQL/PGQ"), "sequel P G Q"),
    (re.compile(r"\$sql"), "dollar sequel"),
    (re.compile(r"PostgreSQL"), "Postgres sequel"),
    (re.compile(r"MySQL"), "My sequel"),
    (re.compile(r"NoSQL"), "no sequel"),
    (re.compile(r"GraphQL"), "graph Q L"),
    (re.compile(r"\bSQL\b"), "sequel"),
    (re.compile(r"\b26ai\b", re.I), "twenty-six A I"),
    (re.compile(r"\bIoT\b"), "I O T"),
    (re.compile(r"\bCRM\b"), "C R M"),
    (re.compile(r"\bMongoDB\b"), "Mongo D B"),
    (re.compile(r"\bGROUP BY\b"), "group by"),
    (re.compile(r"\bCONNECT BY\b"), "connect by"),
    (re.compile(r"\bFETCH FIRST\b"), "fetch first"),
    (re.compile(r"\bORDER BY\b"), "order by"),
    (re.compile(r"\bBSON\b"), "B son"),
    (re.compile(r"\bOSON\b"), "O son"),
    (re.compile(r"\bJSONB\b"), "JSON B"),
    (re.compile(r"\bUUIDs?\b"), "U U I D"),
    (re.compile(r"\bAPIs?\b"), "A P I"),
    (re.compile(r"\bOLTP\b"), "O L T P"),
    (re.compile(r"\bOLAP\b"), "O L A P"),
    (re.compile(r"\bDDL\b"), "D D L"),
    (re.compile(r"\bDBs?\b"), "D B"),
    (re.compile(r"\bUI\b"), "U I"),
    (re.compile(r"\bAI\b"), "A I"),
    (re.compile(r"\bIDs?\b"), "I D"),
    (re.compile(r"\bvs\.?(?=\s)"), "versus"),
    (re.compile(r"\be\.g\."), "for example"),
    (re.compile(r"\bi\.e\."), "that is"),
    # Homographs / OOV words Kokoro gets wrong (found by asr_check.py); misaki's
    # [word](/phonemes/) override keeps the token text intact for mark alignment.
    (re.compile(r"\bread(?= (?:frequency|cost)\b)"), "[read](/ɹˈid/)"),
    (re.compile(r"\bqueried\b"), "[queried](/kwˈɪɹid/)"),
]
ACTIVE_PRONUNCIATIONS: list[tuple[re.Pattern, str]] = list(DEFAULT_PRONUNCIATIONS)


def set_project_pronunciations(entries) -> None:
    """entries: iterable of (regex_str, replacement) from the script; applied before defaults."""
    global ACTIVE_PRONUNCIATIONS
    ACTIVE_PRONUNCIATIONS = [(re.compile(p), r) for p, r in entries] + list(DEFAULT_PRONUNCIATIONS)


def apply_pronunciations(seg: str) -> tuple[str, list[tuple[int, int, str]]]:
    """Apply the map to one segment. Returns (tts_segment, spans) where spans are
    (start, end, original) character ranges in the *output* that were rewritten."""
    # Collect non-overlapping matches over the original, then rebuild.
    taken: list[tuple[int, int, str]] = []  # (s, e, repl) in original coords
    for pat, repl in ACTIVE_PRONUNCIATIONS:
        for m in pat.finditer(seg):
            s, e = m.span()
            if any(s < te and e > ts for ts, te, _ in taken):
                continue
            taken.append((s, e, repl))
    taken.sort()
    out, spans, cur = [], [], 0
    pos = 0
    for s, e, repl in taken:
        out.append(seg[cur:s])
        pos += s - cur
        spans.append((pos, pos + len(repl), seg[s:e]))
        out.append(repl)
        pos += len(repl)
        cur = e
    out.append(seg[cur:])
    return "".join(out), spans


def prepare(text: str):
    """Split `text` on [[marks]]. Returns (tts_text, marks{name: char_offset}, spans)."""
    text = re.sub(r"\s*\n\s*", " ", text.strip())
    parts = MARK_RE.split(text)  # seg, name, seg, name, seg ...
    tts, marks, spans = "", {}, []
    for i, part in enumerate(parts):
        if i % 2 == 1:
            marks[part] = len(tts)
            continue
        out, sp = apply_pronunciations(part)
        spans += [(s + len(tts), e + len(tts), o) for s, e, o in sp]
        tts += out
    return tts, marks, spans


def plain_text(text: str) -> str:
    return re.sub(r"\s+", " ", MARK_RE.sub("", text)).strip()


# --------------------------------------------------------------------------
def load_script(path: Path):
    spec = importlib.util.spec_from_file_location("narration_script", str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _is_punct(s: str) -> bool:
    return not any(c.isalnum() for c in s)


def synth(pipeline, tts_text: str, voice: str, speed: float):
    """Return (samples float32 @24k, aligned tokens[[text, c0, c1, t0, t1]], has_ts)."""
    import numpy as np

    audio_parts, tokens = [], []
    t_off, c_off, cursor = 0.0, 0, 0
    has_ts = True
    any_tok = False
    for res in pipeline(tts_text, voice=voice, speed=speed):
        if res.audio is None:
            continue
        a = res.audio.detach().cpu().numpy().astype("float32").reshape(-1)
        chunk = res.graphemes
        # locate chunk inside tts_text
        idx = tts_text.find(chunk.strip(), cursor) if chunk.strip() else -1
        if idx < 0:
            idx = cursor
        base = idx
        local = 0
        for tok in (res.tokens or []):
            any_tok = True
            tx = tok.text
            if tok.start_ts is None or tok.end_ts is None:
                if not _is_punct(tx):
                    has_ts = False
                continue
            j = chunk.find(tx, local)
            if j < 0:
                j = chunk.lower().find(tx.lower(), local)
            if j < 0:
                if not _is_punct(tx):
                    has_ts = False
                continue
            local = j + len(tx)
            tokens.append([tx, base + j, base + j + len(tx),
                           t_off + float(tok.start_ts), t_off + float(tok.end_ts)])
        cursor = base + len(chunk.strip())
        audio_parts.append(a)
        t_off += len(a) / SR
    if not audio_parts:
        raise RuntimeError(f"Kokoro produced no audio for: {tts_text!r}")
    audio = np.concatenate(audio_parts)
    if not any_tok:
        has_ts = False
    return audio, tokens, has_ts


def trim(audio, tokens):
    import numpy as np

    thr = 0.01 * max(1e-6, float(np.max(np.abs(audio))))
    idx = np.nonzero(np.abs(audio) > thr)[0]
    if len(idx) == 0:
        return audio, tokens
    keep = int(KEEP_SIL * SR)
    s = max(0, int(idx[0]) - keep)
    e = min(len(audio), int(idx[-1]) + keep)
    shift = s / SR
    return audio[s:e], [[t, c0, c1, max(0.0, a - shift), max(0.0, b - shift)]
                        for t, c0, c1, a, b in tokens]


WORD_RE = re.compile(r"\S+")


def build_words(tts_text: str, tokens, spans, duration: float, has_ts: bool):
    """Word timings [[word, start, end, orig], ...] over tts_text."""
    words = []
    for m in WORD_RE.finditer(tts_text):
        words.append([m.group(), m.start(), m.end()])
    out = []
    n_chars = max(1, sum(len(w[0]) for w in words))
    acc = 0
    for w, c0, c1 in words:
        if has_ts:
            ts = [t for t in tokens if t[1] < c1 and t[2] > c0 and not _is_punct(t[0])]
            if ts:
                start, end = min(t[3] for t in ts), max(t[4] for t in ts)
            else:  # punctuation-only word or lost token: interpolate later
                start = end = None
        else:
            start = duration * acc / n_chars
            end = duration * (acc + len(w)) / n_chars
        acc += len(w)
        # orig: first word of a rewritten span carries the original text
        orig = w
        for s, e, o in spans:
            if c0 >= s and c1 <= e:
                orig = o if c0 == s or tts_text[s:c0].strip() == "" else ""
                break
            if c0 < e and c1 > s:  # partial overlap with span edge
                orig = o if c0 <= s else ""
        out.append([w, start, end, orig])
    # fill gaps
    for i, it in enumerate(out):
        if it[1] is None:
            prev = next((out[j][2] for j in range(i - 1, -1, -1) if out[j][2] is not None), 0.0)
            nxt = next((out[j][1] for j in range(i + 1, len(out)) if out[j][1] is not None), duration)
            it[1], it[2] = prev, max(prev, min(nxt, prev))
    return [[w, round(a, 3), round(b, 3), o] for w, a, b, o in out]


def mark_times(marks, tokens, words, tts_text, duration, has_ts):
    res = {}
    n = max(1, len(tts_text))
    for name, off in marks.items():
        if has_ts:
            cand = [t for t in tokens if t[1] >= off and not _is_punct(t[0])]
            res[name] = round(min(t[3] for t in cand), 3) if cand else round(duration, 3)
        else:
            res[name] = round(duration * off / n, 3)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", default="script.py")
    ap.add_argument("--only", default="")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    script_path = Path(args.script)
    if not script_path.is_absolute():
        script_path = (Path.cwd() / script_path).resolve()
    mod = load_script(script_path)
    voice = getattr(mod, "VOICE", "af_heart")
    speed = float(getattr(mod, "SPEED", 1.1))
    set_project_pronunciations(getattr(mod, "PRONUNCIATIONS", []))
    only = {s.strip() for s in args.only.split(",") if s.strip()}
    scenes = [s for s in mod.SCENES if not only or s["id"] in only]
    if only:
        missing = only - {s["id"] for s in mod.SCENES}
        if missing:
            sys.exit(f"Unknown scene ids: {sorted(missing)}")

    import numpy as np
    import soundfile as sf

    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {"voice": voice, "speed": speed, "scenes": {}}
    if MANIFEST.exists():
        try:
            old = json.loads(MANIFEST.read_text(encoding="utf-8"))
            manifest["scenes"] = old.get("scenes", {})
        except Exception:
            pass
    manifest["voice"], manifest["speed"] = voice, speed

    pipeline = None

    def get_pipeline():
        nonlocal pipeline
        if pipeline is None:
            from kokoro import KPipeline
            print("[tts] loading Kokoro-82M ...", flush=True)
            pipeline = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")
        return pipeline

    total_words, total_sec, synth_count, cached = 0, 0.0, 0, 0
    t0 = time.time()
    for sc in scenes:
        sid = sc["id"]
        sdir = AUDIO_DIR / sid
        sdir.mkdir(parents=True, exist_ok=True)
        beats_out = {}
        sc_dur = 0.0
        for b in sc["beats"]:
            bid = b["id"]
            tts_text, marks, spans = prepare(b["text"])
            key = hashlib.sha1(f"{voice}|{speed}|{tts_text}".encode("utf-8")).hexdigest()
            cj, cw = CACHE_DIR / f"{key}.json", CACHE_DIR / f"{key}.wav"
            if not args.force and cj.exists() and cw.exists():
                data = json.loads(cj.read_text(encoding="utf-8"))
                audio, _ = sf.read(str(cw), dtype="float32")
                tokens, has_ts = data["tokens"], data["has_ts"]
                cached += 1
            else:
                audio, tokens, has_ts = synth(get_pipeline(), tts_text, voice, speed)
                audio, tokens = trim(audio, tokens)
                sf.write(str(cw), audio, SR, subtype="PCM_16")
                cj.write_text(json.dumps({"tokens": tokens, "has_ts": has_ts}), encoding="utf-8")
                synth_count += 1
            wav = sdir / f"{bid}.wav"
            # per-beat wav == cache wav; leave unchanged files alone so mtimes stay stable
            # (build.py --stale compares them against rendered scene videos)
            if not wav.exists() or wav.read_bytes() != cw.read_bytes():
                shutil.copyfile(cw, wav)
            dur = len(audio) / SR
            words = build_words(tts_text, tokens, spans, dur, has_ts)
            beats_out[bid] = {
                "wav": f"{sid}/{bid}.wav",
                "duration": round(dur, 3),
                "marks": mark_times(marks, tokens, words, tts_text, dur, has_ts),
                "words": words,
                "text": plain_text(b["text"]),
                "tts_text": tts_text,
                "timing": "tokens" if has_ts else "estimated",
            }
            if not has_ts:
                print(f"[tts] WARNING {sid}/{bid}: no token timestamps; using estimates")
            sc_dur += dur
            total_words += len(plain_text(b["text"]).split())
        manifest["scenes"][sid] = {"beats": beats_out}
        total_sec += sc_dur
        print(f"[tts] {sid:<28} {sc_dur:7.1f}s  ({len(beats_out)} beats)", flush=True)

    MANIFEST.write_text(json.dumps(manifest, indent=1, ensure_ascii=False), encoding="utf-8")
    wpm = total_words / (total_sec / 60) if total_sec else 0
    print(f"[tts] synthesized {synth_count}, cached {cached}; "
          f"total {total_sec:.1f}s ({total_sec/60:.2f} min), {total_words} words, "
          f"{wpm:.0f} wpm; wall {time.time()-t0:.0f}s")
    if wpm > 175:
        print("[tts] NOTE: pace above 175 wpm - consider SPEED < 1.0 or trimming text")
    print(f"[tts] manifest: {MANIFEST}")


if __name__ == "__main__":
    main()

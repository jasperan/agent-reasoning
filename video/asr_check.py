"""Transcribe every narration WAV with faster-whisper and report per-beat WER.

    python asr_check.py [--script S] [--only SCENE_ID[,..]] [--threshold 0.15]   (env ASR_DEVICE=cuda|cpu)

Expected text = the spoken form (manifest tts_text), so pronunciation rewrites are
already undone from the script's point of view; both sides are normalized further.
Writes build/asr_report.md (sorted by WER) and prints beats above the threshold.
"""
from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
AUDIO = HERE / "build" / "audio"
REPORT = HERE / "build" / "asr_report.md"

UNITS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
    "sixteen seventeen eighteen nineteen".split())}
TENS = {w: 10 * (i + 2) for i, w in enumerate(
    "twenty thirty forty fifty sixty seventy eighty ninety".split())}
SCALES = {"hundred": 100, "thousand": 1000, "million": 10 ** 6, "billion": 10 ** 9}

# spoken-form <-> written-form equivalences, applied to BOTH sides on token level
PHRASES = [
    (r"\bsql\b", "sequel"), (r"\bs q l\b", "sequel"), (r"\bmongo ?d ?b\b", "mongodb"),
    (r"\bi o t\b", "iot"), (r"\bc r m\b", "crm"), (r"\bp g q\b", "pgq"),
    (r"\ba i\b", "ai"), (r"\bjson\b", "json"), (r"\bj son\b", "json"),
    (r"\bokay\b", "ok"), (r"\bpostgres sequel\b", "postgresql"),
]


def words_to_numbers(tokens: list[str]) -> list[str]:
    """Collapse runs of English number words into digits (up to billions, 'point' decimals)."""
    out, i = [], 0

    def isnum(t):
        return t in UNITS or t in TENS or t in SCALES

    while i < len(tokens):
        t = tokens[i]
        if not isnum(t):
            out.append(t)
            i += 1
            continue
        total, cur, j, any_ = 0, 0, i, False
        while j < len(tokens):
            w = tokens[j]
            if w in UNITS:
                cur += UNITS[w]
            elif w in TENS:
                cur += TENS[w]
            elif w == "hundred":
                cur = max(cur, 1) * 100
            elif w in ("thousand", "million", "billion"):
                total += max(cur, 1) * SCALES[w]
                cur = 0
            elif w == "and" and j + 1 < len(tokens) and isnum(tokens[j + 1]) and any_:
                pass
            else:
                break
            any_ = True
            j += 1
        val = str(total + cur)
        if j + 1 < len(tokens) and tokens[j] == "point" and tokens[j + 1] in UNITS:
            val += "." + str(UNITS[tokens[j + 1]])
            j += 2
        out.append(val)
        i = j
    return out


def normalize(s: str) -> list[str]:
    s = s.lower().replace("&", " and ").replace("-", " ")
    s = re.sub(r"(?<=\d),(?=\d{3})", "", s)          # 2,700 -> 2700
    s = re.sub(r"[^\w\s.]", " ", s)
    s = re.sub(r"(?<!\d)\.|\.(?!\d)", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    for pat, rep in PHRASES:
        s = re.sub(pat, rep, s)
    toks = words_to_numbers(s.split())
    # 'million' etc. after decimal digits: "1.2 million" -> 1200000
    out = []
    for t in toks:
        if out and t in SCALES and re.fullmatch(r"\d+(\.\d+)?", out[-1]):
            out[-1] = str(int(round(float(out[-1]) * SCALES[t])))
        else:
            out.append(t)
    # collapse runs of >=2 single letters ("d d l" -> "ddl")
    res, run = [], []
    for t in out + [""]:
        if len(t) == 1 and t.isalpha():
            run.append(t)
            continue
        if run:
            res.append("".join(run))
            run = []
        if t:
            res.append(t)
    return res


def wer(ref: list[str], hyp: list[str]) -> float:
    n, m = len(ref), len(hyp)
    d = list(range(m + 1))
    for i in range(1, n + 1):
        prev, d[0] = d[0], i
        for j in range(1, m + 1):
            cur = d[j]
            d[j] = min(d[j] + 1, d[j - 1] + 1, prev + (ref[i - 1] != hyp[j - 1]))
            prev = cur
    return d[m] / max(1, n)


def load_model():
    """faster-whisper small.en on CUDA when usable, else CPU int8. Env ASR_DEVICE=cuda|cpu|auto."""
    from faster_whisper import WhisperModel
    want = os.environ.get("ASR_DEVICE", "auto").lower()
    if want in ("auto", "cuda"):
        try:
            import torch
            ok = torch.cuda.is_available()
        except Exception:
            ok = False
        if ok or want == "cuda":
            try:
                import numpy as np
                m = WhisperModel("small.en", device="cuda", compute_type="float16")
                list(m.transcribe(np.zeros(16000, dtype="float32"))[0])  # surfaces missing cuBLAS/cuDNN
                print("[asr] faster-whisper small.en on cuda (float16)", flush=True)
                return m
            except Exception as e:
                print(f"[asr] CUDA unavailable for faster-whisper ({type(e).__name__}: {e}); using CPU",
                      flush=True)
    print("[asr] faster-whisper small.en on cpu (int8)", flush=True)
    return WhisperModel("small.en", device="cpu", compute_type="int8")


def script_scene_ids(path: str):
    import importlib.util
    p = Path(path)
    if not p.is_absolute():
        p = (Path.cwd() / p).resolve()
    spec = importlib.util.spec_from_file_location("narration_script", str(p))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return {s["id"] for s in mod.SCENES}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", default="", help="restrict the check to this script's scenes")
    ap.add_argument("--only", default="")
    ap.add_argument("--threshold", type=float, default=0.15)
    args = ap.parse_args()
    only = {s for s in args.only.split(",") if s}
    if args.script:
        ids = script_scene_ids(args.script)
        only = (only & ids) if only else ids
    manifest = json.loads((AUDIO / "manifest.json").read_text(encoding="utf-8"))

    model = load_model()

    rows = []
    for sid, sc in manifest["scenes"].items():
        if only and sid not in only:
            continue
        for bid, b in sc["beats"].items():
            segs, _ = model.transcribe(str(AUDIO / b["wav"]), language="en", beam_size=5)
            heard = " ".join(s.text.strip() for s in segs)
            ref, hyp = normalize(b["tts_text"]), normalize(heard)
            rows.append((wer(ref, hyp), sid, bid, b["tts_text"], heard))
            print(f"[asr] {sid}/{bid} WER {rows[-1][0]:.2f}", flush=True)
    rows.sort(reverse=True)
    lines = ["# ASR check (faster-whisper small.en)", "",
             f"Beats: {len(rows)}; mean WER {sum(r[0] for r in rows) / max(1, len(rows)):.3f}", ""]
    for w, sid, bid, exp, heard in rows:
        lines += [f"## {sid}/{bid} - WER {w:.2f}", f"- expected: {exp}", f"- heard:    {heard}", ""]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    bad = [r for r in rows if r[0] > args.threshold]
    print(f"\n[asr] report: {REPORT}\n[asr] beats with WER > {args.threshold}: {len(bad)}")
    for w, sid, bid, exp, heard in bad:
        print(f"  {sid}/{bid} WER {w:.2f}\n    expected: {exp}\n    heard:    {heard}")


if __name__ == "__main__":
    main()

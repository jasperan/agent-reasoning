"""Render scenes with Manim and assemble the final MP4 (+ SRT + soft subtitles).

    python build.py render   [--script S] [-q l|m|h] [--scenes A,B] [--jobs 4]
    python build.py assemble [--script S] [-q l|m|h] [--scenes A,B]
    python build.py all      ...
    python build.py doctor   (environment self-check; non-zero exit on hard failures)

Output stem is the script's SLUG (default: script file stem) -> out/<slug>.mp4 + .srt.

All paths are relative to video/ (this file's directory); cwd is forced to it.
Each scene renders in its own subprocess with its own media dir
(build/media/<SCENE_ID>/) so parallel LaTeX/text caches never collide:
  build/media/<SID>/videos/<scene file stem>/<res>p<fps>/<SID>.mp4
"""
from __future__ import annotations

import argparse
import os
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUILD = HERE / "build"
OUT = HERE / "out"
QUALITY = {"l": ("l", "480p15"), "m": ("m", "720p30"), "h": ("h", "1080p60")}
VIDEOS = Path(os.environ.get("EXPLAINER_VIDEOS", "/home/ubuntu/personal/videos/explainers"))  # single delivery root


def _deliver(slug: str, files: list[Path]) -> None:
    """Copy a final (-q h) render to VIDEOS/repos/<repo>/<slug>/, the jasperan-explainer delivery layout."""
    repo = next((d for d in (HERE, *HERE.parents) if (d / ".git").exists()), HERE)
    if not VIDEOS.parent.is_dir():
        print(f"[assemble] {VIDEOS.parent} not found (set EXPLAINER_VIDEOS): files stay in out/")
        return
    dest = VIDEOS / "repos" / repo.name / slug
    dest.mkdir(parents=True, exist_ok=True)
    for f in files:
        if f.exists():
            print(f"[assemble] delivered {shutil.copy2(f, dest / f.name)}")



# ---------------------------------------------------------------- helpers
def load_script(path: str):
    p = Path(path)
    if not p.is_absolute():
        p = (Path.cwd() / p).resolve()
    spec = importlib.util.spec_from_file_location("narration_script", str(p))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, p


def scene_file(sid: str) -> Path:
    return HERE / "scenes" / f"{sid.lower()}.py"


def video_path(sid: str, q: str) -> Path:
    return BUILD / "media" / sid / "videos" / scene_file(sid).stem / QUALITY[q][1] / f"{sid}.mp4"


def select(mod, only: str):
    ids = [s["id"] for s in mod.SCENES]
    if only:
        want = [s.strip() for s in only.split(",") if s.strip()]
        bad = [w for w in want if w not in ids]
        if bad:
            sys.exit(f"Unknown scene ids {bad}; script has {ids}")
        ids = [i for i in ids if i in want]
    return ids


def ffprobe(path: Path, *args: str) -> str:
    return subprocess.run(["ffprobe", "-v", "error", *args, str(path)], capture_output=True,
                          text=True, check=True).stdout.strip()


def duration(path: Path) -> float:
    return float(ffprobe(path, "-show_entries", "format=duration", "-of", "csv=p=0"))


def has_audio(path: Path) -> bool:
    return bool(ffprobe(path, "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0"))


# ---------------------------------------------------------------- render
def render(ids, q, jobs, script_path):
    (BUILD / "logs").mkdir(parents=True, exist_ok=True)
    todo = []
    for sid in ids:
        if not scene_file(sid).exists():
            print(f"[render] WARNING: {scene_file(sid).relative_to(HERE)} does not exist - skipping {sid}")
            continue
        todo.append(sid)

    def run(sid):
        cmd = [sys.executable, "-m", "manim", f"-q{QUALITY[q][0]}", "--progress_bar", "none",
               "--media_dir", f"build/media/{sid}", str(scene_file(sid).relative_to(HERE)), sid]
        if q == "h":
            cmd.append("--disable_caching")
        t0 = time.time()
        log = BUILD / "logs" / f"{sid}.log"
        with open(log, "w", encoding="utf-8") as f:
            rc = subprocess.run(cmd, cwd=HERE, stdout=f, stderr=subprocess.STDOUT).returncode
        return sid, rc, time.time() - t0, log

    failed = []
    with ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        futs = [ex.submit(run, sid) for sid in todo]
        for fu in as_completed(futs):
            sid, rc, dt, log = fu.result()
            if rc == 0:
                print(f"[render] ok    {sid:<28} {dt:6.0f}s")
            else:
                failed.append(sid)
                tail = "\n".join(log.read_text(encoding="utf-8", errors="replace").splitlines()[-25:])
                print(f"[render] FAIL  {sid:<28} {dt:6.0f}s  (log: {log})\n{tail}")
    if failed:
        sys.exit(f"[render] failed scenes: {failed}")
    return todo


# ---------------------------------------------------------------- subtitles
def srt_ts(t: float) -> str:
    t = max(0.0, t)
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def original_word_times(beat: dict):
    """[(orig_word, start, end)] aligned to beat['text'].split(); None if alignment fails."""
    orig_words = beat["text"].split()
    groups = []
    for w in beat["words"]:
        word, a, b = w[0], w[1], w[2]
        orig = w[3] if len(w) > 3 else word
        if orig == "" and groups:
            groups[-1][2] = b
        else:
            groups.append([orig, a, b])
    # misaki can merge several words into one token ("GROUP BY"): split its span by characters
    spans = []
    for text, a, b in groups:
        parts = text.split() or [text]
        n = max(1, sum(len(p) for p in parts))
        acc = 0
        for p in parts:
            spans.append((a + (b - a) * acc / n, a + (b - a) * (acc + len(p)) / n))
            acc += len(p)
    if len(spans) != len(orig_words):
        return None
    return [(ow, s, e) for ow, (s, e) in zip(orig_words, spans)]


def split_cues(words, max_chars=80):
    """words: [(text, start, end)] -> list of [(text,start,end)] cues (sentence, then commas)."""
    sentences, cur = [], []
    for w in words:
        cur.append(w)
        if re.search(r"[.!?][\"')\]]*$", w[0]):
            sentences.append(cur)
            cur = []
    if cur:
        sentences.append(cur)

    def length(ws):
        return len(" ".join(x[0] for x in ws))

    def split(ws):
        if length(ws) <= max_chars:
            return [ws]
        # best split at a comma/semicolon/colon nearest the middle, else at a space
        cands = [i + 1 for i, x in enumerate(ws[:-1]) if re.search(r"[,;:]$", x[0])]
        if not cands:
            cands = list(range(1, len(ws)))
        mid = length(ws) / 2
        best = min(cands, key=lambda i: abs(length(ws[:i]) - mid))
        return split(ws[:best]) + split(ws[best:])

    cues = []
    for s in sentences:
        cues += split(s)
    return cues


def build_srt(ids, durations, manifest, out_srt: Path):
    cues_all = []
    offset = 0.0
    for sid in ids:
        tpath = BUILD / "timing" / f"{sid}.json"
        beats = manifest["scenes"].get(sid, {}).get("beats", {})
        if tpath.exists() and beats:
            timing = json.loads(tpath.read_text(encoding="utf-8"))
            for tb in timing["beats"]:
                b = beats.get(tb["id"])
                if not b:
                    continue
                ws = original_word_times(b)
                if ws is None:  # proportional fallback
                    toks = b["text"].split()
                    n = max(1, sum(len(t) for t in toks))
                    acc, ws = 0, []
                    for t in toks:
                        ws.append((t, b["duration"] * acc / n, b["duration"] * (acc + len(t)) / n))
                        acc += len(t)
                for cue in split_cues(ws):
                    text = " ".join(x[0] for x in cue)
                    cues_all.append([offset + tb["start"] + cue[0][1],
                                     offset + tb["start"] + cue[-1][2] + 0.15, text])
        offset += durations[sid]
    cues_all.sort(key=lambda c: c[0])
    for a, b in zip(cues_all, cues_all[1:]):  # no overlaps; bridge tiny gaps
        a[1] = min(a[1], b[0] - 0.02)
        if b[0] - a[1] < 0.3:
            a[1] = b[0] - 0.02
    lines = []
    for i, (a, b, t) in enumerate(cues_all, 1):
        lines += [str(i), f"{srt_ts(a)} --> {srt_ts(max(b, a + 0.3))}", t, ""]
    out_srt.write_text("\n".join(lines), encoding="utf-8")
    return len(cues_all)


# ---------------------------------------------------------------- assemble
def assemble(ids, q, slug):
    OUT.mkdir(exist_ok=True)
    vids, used = [], []
    for sid in ids:
        p = video_path(sid, q)
        if not p.exists():
            print(f"[assemble] WARNING: no rendered video for {sid} at {p.relative_to(HERE)} - skipping")
            continue
        vids.append(p)
        used.append(sid)
    if not vids:
        sys.exit("[assemble] nothing to assemble")
    durs = {sid: duration(p) for sid, p in zip(used, vids)}
    manifest = json.loads((BUILD / "audio" / "manifest.json").read_text(encoding="utf-8"))
    name = slug
    srt = OUT / f"{name}.srt"
    mp4 = OUT / f"{name}.mp4"
    n = build_srt(used, durs, manifest, srt)
    print(f"[assemble] {len(used)} scenes, {sum(durs.values()):.1f}s, {n} subtitle cues -> {srt.name}")

    fps_str = ffprobe(vids[0], "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate",
                      "-of", "csv=p=0")
    wh = ffprobe(vids[0], "-select_streams", "v:0", "-show_entries", "stream=width,height",
                 "-of", "csv=p=0:s=x")
    inputs, filt = [], []
    for i, (sid, p) in enumerate(zip(used, vids)):
        inputs += ["-i", str(p)]
        filt.append(f"[{i}:v]scale={wh.replace('x', ':')},setsar=1,fps={fps_str},format=yuv420p[v{i}]")
        d = durs[sid]
        if has_audio(p):
            filt.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{d:.3f},"
                        f"asetpts=N/SR/TB[a{i}]")
        else:
            filt.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{d:.3f},asetpts=N/SR/TB[a{i}]")
    cat = "".join(f"[v{i}][a{i}]" for i in range(len(vids)))
    filt.append(f"{cat}concat=n={len(vids)}:v=1:a=1[vc][ac]")
    filt.append("[ac]loudnorm=I=-16:TP=-1.5:LRA=11[aout]")
    n_in = len(vids)
    cmd = ["ffmpeg", "-y", "-v", "error", "-stats", *inputs, "-i", str(srt),
           "-filter_complex", ";".join(filt),
           "-map", "[vc]", "-map", "[aout]", "-map", f"{n_in}:0",
           "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
           "-c:s", "mov_text", "-metadata:s:s:0", "language=eng",
           "-movflags", "+faststart", str(mp4)]
    r = subprocess.run(cmd, cwd=HERE)
    if r.returncode:
        sys.exit("[assemble] ffmpeg failed")
    print(f"[assemble] wrote {mp4}  ({duration(mp4):.1f}s, {mp4.stat().st_size/1e6:.1f} MB)")
    if q == "h":
        _deliver(slug, [mp4, srt])


# ---------------------------------------------------------------- doctor
def doctor() -> int:
    """Environment self-check. Returns the number of hard failures."""
    import platform
    import shutil
    import tempfile
    win = sys.platform == "win32"
    fails, warns = [], []

    def ok(msg):
        print(f"  [ ok ] {msg}")

    def bad(msg, hint):
        fails.append(msg)
        print(f"  [FAIL] {msg}\n         fix: {hint}")

    def warn(msg, hint):
        warns.append(msg)
        print(f"  [warn] {msg}\n         hint: {hint}")

    def hint(win_h, lin_h):
        return win_h if win else lin_h

    print(f"explainer doctor ({platform.system()} {platform.machine()})")
    v = sys.version_info
    if v >= (3, 10):
        (ok if v < (3, 14) else (lambda m: warn(m, "3.12 is the verified version")))(
            f"python {v.major}.{v.minor}.{v.micro} ({sys.executable})")
    else:
        bad(f"python {v.major}.{v.minor} too old", "recreate the venv: uv venv --python 3.12 --seed")

    for tool in ("ffmpeg", "ffprobe"):
        p = shutil.which(tool)
        if p:
            line = subprocess.run([tool, "-version"], capture_output=True, text=True).stdout.splitlines()[0]
            ok(f"{tool}: {line}")
        else:
            bad(f"{tool} not on PATH", hint("choco install ffmpeg  (or winget install Gyan.FFmpeg)",
                                           "sudo apt install ffmpeg"))

    tex_ok = True
    for tool in ("latex", "dvisvgm"):
        p = shutil.which(tool)
        if p:
            ok(f"{tool}: {p}")
        else:
            tex_ok = False
            bad(f"{tool} not on PATH", hint("install TeX Live or MiKTeX (must include dvisvgm) and reopen the shell",
                                           "sudo apt install texlive texlive-latex-extra  (dvisvgm is in texlive-binaries)"))

    try:
        import manim
        ok(f"manim {manim.__version__}")
        if tex_ok:
            from manim import MathTex, config
            with tempfile.TemporaryDirectory() as td:
                config.media_dir = td
                config.verbosity = "ERROR"
                MathTex(r"x^2 + \sum_i y_i")
            ok("MathTex render (latex + dvisvgm) works")
    except Exception as e:
        bad(f"manim/MathTex failed: {type(e).__name__}: {str(e)[:200]}",
            hint("check TeX Live is complete and on PATH; pip install manim==0.21.0",
                 "sudo apt install build-essential python3-dev pkg-config libcairo2-dev libpango1.0-dev texlive-latex-extra; "
                 "then reinstall requirements.txt"))

    try:
        sys.path.insert(0, str(HERE))
        from lib import theme
        where = f" ({theme.CMU_DIR})" if theme.CMU_DIR else ""
        line = f"serif font: {theme.SERIF} [source: {theme.SERIF_SOURCE}]{where}"
        if theme.FONTS_OK:
            ok(line)
        else:
            warn(line, hint("install TeX Live/MiKTeX or set CMU_FONT_DIR to the cm-unicode folder",
                            "sudo apt install fonts-cmu  (or set CMU_FONT_DIR)"))
        import manimpango
        mono_line = f"mono font: {theme.MONO} [source: {theme.MONO_SOURCE}]"
        if theme.MONO in set(manimpango.list_fonts()) or theme.MONO == "monospace":
            ok(mono_line)
        else:
            warn(mono_line + " - not found by Pango",
                 hint("set EXPLAINER_MONO_FONT to an installed monospace family",
                      "sudo apt install fonts-dejavu  (or set EXPLAINER_MONO_FONT)"))
    except Exception as e:
        bad(f"font resolution failed: {type(e).__name__}: {e}", "pip install -r requirements.txt")

    for mod_name in ("kokoro", "misaki", "espeakng_loader", "soundfile", "faster_whisper"):
        try:
            __import__(mod_name)
            ok(f"import {mod_name}")
        except Exception as e:
            bad(f"import {mod_name} failed: {type(e).__name__}: {str(e)[:120]}",
                "uv pip install --python <venv python> -r requirements.txt")

    try:
        import torch
        if torch.cuda.is_available():
            ok(f"torch {torch.__version__}: cuda ({torch.cuda.get_device_name(0)})")
        else:
            warn(f"torch {torch.__version__}: cpu only (Kokoro still works, slower)",
                 hint("expected on machines without an NVIDIA GPU",
                      "check `nvidia-smi`; on Linux the PyPI torch wheel is the CUDA build"))
    except Exception as e:
        bad(f"import torch failed: {e}", "reinstall requirements.txt")

    print(f"summary: {len(fails)} failure(s), {len(warns)} warning(s)")
    return len(fails)


def stale_scenes(ids, q):
    """Scenes whose output at quality q is missing/older than lib/*.py, scene file or audio."""
    lib_m = max([p.stat().st_mtime for p in (HERE / "lib").glob("*.py")] or [0.0])
    out = []
    for sid in ids:
        sf, mp4 = scene_file(sid), video_path(sid, q)
        if not sf.exists():
            continue
        if not mp4.exists():
            out.append(sid)
            continue
        wavs = list((BUILD / "audio" / sid).glob("*.wav"))
        newest = max([lib_m, sf.stat().st_mtime] + [w.stat().st_mtime for w in wavs])
        if mp4.stat().st_mtime < newest:
            out.append(sid)
    return out

def gallery(q: str) -> int:
    """Render every Gallery* scene of scenes/_gallery.py as a still -> build/gallery/<Name>.png."""
    src = HERE / "scenes" / "_gallery.py"
    names = re.findall(r"^class (Gallery\w*)\(", src.read_text(encoding="utf-8"), re.M)
    if not names:
        print("[gallery] no Gallery* scenes found")
        return 1
    mdir = "build/media/_gallery"
    cmd = [sys.executable, "-m", "manim", f"-q{QUALITY[q][0]}", "-s", "--progress_bar", "none",
           "--media_dir", mdir, str(src.relative_to(HERE)), *names]
    t0 = time.time()
    rc = subprocess.run(cmd, cwd=HERE).returncode
    if rc:
        return rc
    dest = BUILD / "gallery"
    dest.mkdir(parents=True, exist_ok=True)
    for n in names:
        hits = sorted((HERE / mdir).rglob(f"{n}_ManimCE_*.png"), key=lambda p: p.stat().st_mtime)
        if not hits:
            print(f"[gallery] missing still for {n}")
            return 1
        shutil.copyfile(hits[-1], dest / f"{n}.png")
        print(f"[gallery] {dest / (n + '.png')}")
    print(f"[gallery] {len(names)} stills in {time.time() - t0:.0f}s")
    return 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["render", "assemble", "all", "doctor", "gallery"])
    ap.add_argument("--script", default="script.py")
    ap.add_argument("-q", default="m", choices=list(QUALITY))
    ap.add_argument("--scenes", default="")
    ap.add_argument("--jobs", type=int, default=4,
                    help="parallel renders; >6 concurrent 1080p60 renders can exhaust memory")
    ap.add_argument("--stale", action="store_true",
                    help="render only scenes whose mp4 is missing or older than lib/*.py, "
                         "the scene file or that scene's narration audio")
    a = ap.parse_args()
    if a.cmd == "gallery":
        sys.exit(gallery(a.q))
    if a.cmd == "doctor":
        sys.exit(1 if doctor() else 0)
    mod, script_path = load_script(a.script)
    ids = select(mod, a.scenes)
    slug = getattr(mod, "SLUG", script_path.stem.strip("_"))
    if a.cmd in ("render", "all"):
        todo = stale_scenes(ids, a.q) if a.stale else ids
        if a.stale:
            print(f"[render] stale scenes ({len(todo)}/{len(ids)}): {todo}")
        render(todo, a.q, a.jobs, script_path)
    if a.cmd in ("assemble", "all"):
        assemble(ids, a.q, slug)


if __name__ == "__main__":
    main()

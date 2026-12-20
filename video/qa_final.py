"""Automated QA of the assembled video (run after build.py assemble/all).

    python qa_final.py [--script S] [-q l|m|h] [--empty-thresh 0.002]

Lead-in = beat start to first mark (cap 6 s, skipped under 1.6 s); frames change when > 0.04 % of pixels
move by > 12 grey levels (320x180, 5 fps). Beats start after chapter cards, so cards are never scanned.

Checks (FAIL => exit code 1): parts-vs-whole duration drift > 0.1 s, missing video/audio/
subtitle stream, SRT cues containing "[[", "](/" or IPA characters, A/V sync spread > 0.15 s.
Informational/warnings: silences >= 2 s, empty visuals, loudness off -16 LUFS by > 1.
Writes build/qa/final_report.md and build/qa/final_marks_sheet.png.
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import BUILD, HERE, OUT, QUALITY, duration, ffprobe, load_script, select, video_path  # noqa: E402

IPA = "ɹˈˌəɪʊæʌɑɔðθʃʒŋɾᵊ"
QA = BUILD / "qa"


def ffmpeg_stderr(args: list[str]) -> str:
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args], capture_output=True,
                          text=True, encoding="utf-8", errors="replace").stderr


def silences(path: Path, noise: str, d: float, ss: float | None = None, t: float | None = None):
    """[(start, end)] of silences; times relative to the -ss point when given."""
    pre = (["-ss", f"{ss:.3f}"] if ss is not None else []) + (["-t", f"{t:.3f}"] if t else [])
    err = ffmpeg_stderr([*pre, "-i", str(path), "-vn", "-af", f"silencedetect=noise={noise}:d={d}",
                         "-f", "null", "-"])
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: (-?[\d.]+)", err)]
    return starts, ends


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", default="script.py")
    ap.add_argument("-q", default="h", choices=list(QUALITY))
    ap.add_argument("--empty-thresh", type=float, default=0.002)
    a = ap.parse_args()
    mod, script_path = load_script(a.script)
    ids = select(mod, "")
    slug = getattr(mod, "SLUG", script_path.stem.strip("_"))
    final, srt = OUT / f"{slug}.mp4", OUT / f"{slug}.srt"
    if not final.exists():
        sys.exit(f"{final} not found - run build.py all first")
    manifest = json.loads((BUILD / "audio" / "manifest.json").read_text(encoding="utf-8"))

    lines, fails, warns = [], [], []

    def say(s=""):
        print(s)
        lines.append(s)

    def section(title):
        say(f"\n## {title}")

    say(f"# Final QA: {final.name}")

    # 1. offsets + drift --------------------------------------------------------
    section("1. Scene offsets and drift")
    offs, durs, used, t = {}, {}, [], 0.0
    for sid in ids:
        p = video_path(sid, a.q)
        if not p.exists():
            continue
        offs[sid], durs[sid] = t, duration(p)
        t += durs[sid]
        used.append(sid)
    total = duration(final)
    drift = total - t
    say(f"scenes: {len(used)}; sum of parts {t:.3f}s; final {total:.3f}s; drift {drift:+.3f}s")
    if abs(drift) > 0.1:
        fails.append(f"duration drift {drift:+.3f}s > 0.1s")

    def locate(x):
        sid = used[0]
        for s in used:
            if offs[s] <= x:
                sid = s
        return sid, x - offs[sid]

    # 2. streams ----------------------------------------------------------------
    section("2. Streams")
    info = json.loads(ffprobe(final, "-show_entries",
                              "stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate:stream_tags=language",
                              "-of", "json"))
    by = {}
    for s in info["streams"]:
        by.setdefault(s["codec_type"], s)
    v, au, sub = by.get("video"), by.get("audio"), by.get("subtitle")
    say(f"video: {v and (v['codec_name'], str(v.get('width')) + 'x' + str(v.get('height')), v.get('r_frame_rate'))}")
    say(f"audio: {au and (au['codec_name'], au.get('sample_rate'))}")
    say(f"subtitle: {sub and (sub['codec_name'], sub.get('tags', {}).get('language'))}")
    for name, s in (("video", v), ("audio", au), ("subtitle", sub)):
        if not s:
            fails.append(f"missing {name} stream")

    # 3. SRT --------------------------------------------------------------------
    section("3. Subtitles")
    if srt.exists():
        blocks = [b for b in srt.read_text(encoding="utf-8").split("\n\n") if b.strip()]
        cues = [b.splitlines()[2:] for b in blocks]
        say(f"{len(cues)} cues")
        for i, c in enumerate(cues, 1):
            txt = " ".join(c)
            if "[[" in txt or "](/" in txt or any(ch in IPA for ch in txt):
                fails.append(f"SRT cue {i} contains markup/IPA: {txt[:80]!r}")
    else:
        fails.append(f"{srt} missing")

    # 4. silences ---------------------------------------------------------------
    section("4. Silences >= 2 s (informational)")
    s_starts, s_ends = silences(final, "-45dB", 2)
    n = 0
    for i, st in enumerate(s_starts):
        en = s_ends[i] if i < len(s_ends) else total
        sid, rel = locate(st)
        say(f"- {sid} @ {rel:.2f}s (abs {st:.2f}s): {en - st:.1f}s")
        n += 1
    if not n:
        say("none")

    # 5. empty visuals ----------------------------------------------------------
    section("5. Empty visuals")
    W, H, FPS = 320, 180, 4
    raw = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-v", "error", "-i", str(final), "-an",
                          "-vf", f"fps={FPS},scale={W}:{H},format=gray", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    frames = np.frombuffer(raw, dtype=np.uint8)
    frames = frames[: len(frames) // (W * H) * W * H].reshape(-1, W * H)
    lit = (frames > 60).mean(axis=1) if len(frames) else np.array([])
    run_start, found = None, 0
    for i in range(len(lit) + 1):
        empty = i < len(lit) and lit[i] < a.empty_thresh
        if empty and run_start is None:
            run_start = i
        elif not empty and run_start is not None:
            span = (i - run_start) / FPS
            if span > 1.5:
                sid, rel = locate(run_start / FPS)
                say(f"- {sid} @ {rel:.2f}s (abs {run_start / FPS:.2f}s): empty for {span:.1f}s")
                warns.append(f"empty visuals {sid} @ {rel:.1f}s for {span:.1f}s")
                found += 1
            run_start = None
    if not found:
        say(f"none (lit fraction < {a.empty_thresh} for > 1.5 s)")

    # 6. static lead-ins --------------------------------------------------------
    section("6. Static lead-ins (>= 1.5 s without motion before the first mark)")
    LW, LH, LFPS = 320, 180, 5
    rows = []
    for sid in used:
        tp = BUILD / "timing" / f"{sid}.json"
        if not tp.exists():
            continue
        for tb in json.loads(tp.read_text(encoding="utf-8"))["beats"]:
            mb = manifest["scenes"].get(sid, {}).get("beats", {}).get(tb["id"], {})
            marks = sorted(mb.get("marks", {}).values())
            lead = min(marks[0] if marks else tb["duration"], 6.0)
            if lead < 1.6:
                continue
            t0 = offs[sid] + tb["start"]
            raw = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-v", "error", "-ss", f"{t0:.3f}",
                                  "-t", f"{lead:.3f}", "-i", str(final), "-an",
                                  "-vf", f"fps={LFPS},scale={LW}:{LH},format=gray", "-f", "rawvideo", "-"],
                                 capture_output=True).stdout
            fr = np.frombuffer(raw, dtype=np.uint8)
            fr = fr[: len(fr) // (LW * LH) * LW * LH].reshape(-1, LH, LW).astype(np.int16)
            if len(fr) < 2:
                continue
            changed = (np.abs(np.diff(fr, axis=0)) > 12).mean(axis=(1, 2)) > 0.0004
            run = best = 0
            for c in changed:
                run = 0 if c else run + 1
                best = max(best, run)
            static_s = best / LFPS
            if static_s >= 1.5:
                rows.append((sid, tb["id"], t0, lead, static_s, float((fr > 60).mean()) * 100))
    if rows:
        for sid, bid, t0, lead, st, litp in rows:
            say(f"- {sid} {bid} @ abs {t0:.2f}s: lead-in {lead:.2f}s, static {st:.1f}s, mean lit {litp:.2f}%")
            warns.append(f"static lead-in {sid} {bid} (abs {t0:.1f}s): {st:.1f}s without motion")
    else:
        say("none")

    # 7. A/V sync ---------------------------------------------------------------
    section("7. A/V sync (speech onset vs expected beat start)")
    deltas = []
    for sid in used:
        tp = BUILD / "timing" / f"{sid}.json"
        if not tp.exists():
            continue
        for tb in json.loads(tp.read_text(encoding="utf-8"))["beats"]:
            exp = offs[sid] + tb["start"]
            w0 = max(0.0, exp - 1.2)
            _, ends = silences(final, "-42dB", 0.12, ss=w0, t=2.4)
            cand = [w0 + e for e in ends if abs(w0 + e - exp) <= 1.2]
            if cand:
                on = min(cand, key=lambda x: abs(x - exp))
                deltas.append(on - exp)
    if deltas:
        med, spread = statistics.median(deltas), max(deltas) - min(deltas)
        say(f"{len(deltas)} onsets; median delta {med:+.3f}s; spread {spread:.3f}s "
            f"(min {min(deltas):+.3f}, max {max(deltas):+.3f})")
        if spread > 0.15:
            fails.append(f"A/V sync spread {spread:.3f}s > 0.15s (drift)")
    else:
        say("no onsets found")
        warns.append("A/V sync: no speech onsets found")

    # 8. loudness ---------------------------------------------------------------
    section("8. Loudness")
    err = ffmpeg_stderr(["-i", str(final), "-vn", "-af", "ebur128=framelog=quiet", "-f", "null", "-"])
    mi = re.findall(r"I:\s+(-?[\d.]+) LUFS", err)
    ml = re.findall(r"LRA:\s+([\d.]+) LU", err)
    if mi:
        li = float(mi[-1])
        say(f"integrated {li:.1f} LUFS; LRA {ml[-1] if ml else '?'} LU")
        if abs(li + 16) > 1:
            warns.append(f"integrated loudness {li:.1f} LUFS (target -16)")
    else:
        warns.append("could not parse ebur128 output")
        say("could not parse ebur128 output")

    # 9. mark sheet -------------------------------------------------------------
    section("9. Mark sheet")
    tiles = []  # (abs_time, label)
    for sid in used:
        tp = BUILD / "timing" / f"{sid}.json"
        if not tp.exists():
            continue
        allm = []
        for tb in json.loads(tp.read_text(encoding="utf-8"))["beats"]:
            b = manifest["scenes"].get(sid, {}).get("beats", {}).get(tb["id"], {})
            for name, off in b.get("marks", {}).items():
                allm.append((tb["start"] + off, tb["id"], name))
        allm.sort()
        for tm, bid, name in ([allm[0], allm[-1]] if len(allm) > 1 else allm):
            x = min(total - 0.05, offs[sid] + tm + 0.7)
            tiles.append((x, f"{sid} {bid}/{name} @{tm + 0.7:.1f}s"))
    if tiles:
        from PIL import Image, ImageDraw
        from qa_frames import font
        QA.mkdir(parents=True, exist_ok=True)
        cols, gap, lab = 4, 8, 30
        tw = (1600 - gap * (cols + 1)) // cols
        th = tw * 9 // 16
        rows = -(-len(tiles) // cols)
        sheet = Image.new("RGB", (1600, rows * (th + lab + gap) + gap), (24, 24, 24))
        d, fnt = ImageDraw.Draw(sheet), font(16)
        tmp = QA / "_final_tile.png"
        for i, (x, label) in enumerate(tiles):
            r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{x:.3f}", "-i", str(final),
                                "-frames:v", "1", str(tmp)], capture_output=True)
            r_, c_ = divmod(i, cols)
            px, py = gap + c_ * (tw + gap), gap + r_ * (th + lab + gap)
            if tmp.exists():
                sheet.paste(Image.open(tmp).convert("RGB").resize((tw, th), Image.LANCZOS), (px, py))
                tmp.unlink()
            d.text((px + 3, py + th + 4), label, fill=(255, 255, 0), font=fnt)
        sheet_path = QA / "final_marks_sheet.png"
        sheet.save(sheet_path)
        say(f"{len(tiles)} frames -> {sheet_path}")
    else:
        say("no marks in manifest")

    # summary -------------------------------------------------------------------
    section("Summary")
    for f in fails:
        say(f"- FAIL: {f}")
    for w in warns:
        say(f"- warn: {w}")
    say("RESULT: " + ("FAIL" if fails else "PASS") + f" ({len(fails)} failure(s), {len(warns)} warning(s))")
    QA.mkdir(parents=True, exist_ok=True)
    (QA / "final_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()

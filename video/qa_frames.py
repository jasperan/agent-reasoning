"""Extract QA frames for a rendered scene: one ~0.6 s after every mark and one at every beat end.

    python qa_frames.py SCENE_ID [-q l|m|h] [--script script.py] [--after 0.6]

Writes build/qa/<SCENE_ID>/<beat>_<mark>.png (+ <beat>_@end.png) and a labelled contact
sheet build/qa/<SCENE_ID>_sheet.png (~1600 px wide). Prints total duration vs the sum of
beat durations and any silent gap > 2 s between beats.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUILD = HERE / "build"
QUALITY = {"l": "480p15", "m": "720p30", "h": "1080p60"}


def video_path(sid: str, q: str) -> Path:
    return BUILD / "media" / sid / "videos" / f"{sid.lower()}" / QUALITY[q] / f"{sid}.mp4"


def vid_duration(p: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", str(p)], capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def grab(video: Path, t: float, out: Path):
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", str(video),
                        "-frames:v", "1", str(out)], capture_output=True, text=True)
    if r.returncode or not out.exists():
        raise RuntimeError(f"ffmpeg frame grab failed at {t:.2f}s: {r.stderr}")


def font(size):
    from PIL import ImageFont
    for f in ("consola.ttf", "DejaVuSansMono.ttf", "LiberationMono-Regular.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except Exception:
            pass
    return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scene_id")
    ap.add_argument("-q", default="m", choices=list(QUALITY))
    ap.add_argument("--script", default="script.py")  # accepted for symmetry; manifest/timing suffice
    ap.add_argument("--after", type=float, default=0.6)
    a = ap.parse_args()
    sid = a.scene_id

    video = video_path(sid, a.q)
    if not video.exists():
        sys.exit(f"rendered video not found: {video} (run build.py render -q {a.q} --scenes {sid})")
    tpath = BUILD / "timing" / f"{sid}.json"
    if not tpath.exists():
        sys.exit(f"{tpath} missing - render the scene first")
    timing = json.loads(tpath.read_text(encoding="utf-8"))
    manifest = json.loads((BUILD / "audio" / "manifest.json").read_text(encoding="utf-8"))
    beats_m = manifest["scenes"][sid]["beats"]
    vdur = vid_duration(video)
    if vdur < timing["total"] - 0.5:
        print(f"[qa] TRUNCATED: video {vdur:.2f}s < timing log {timing['total']:.2f}s; the render was "
              "likely killed mid-write (tool timeout or OOM). Re-render this scene.")
        sys.exit(2)

    outdir = BUILD / "qa" / sid
    outdir.mkdir(parents=True, exist_ok=True)
    for f in outdir.glob("*.png"):
        f.unlink()

    tiles = []  # (png, label)
    for tb in timing["beats"]:
        bid, start, dur = tb["id"], tb["start"], tb["duration"]
        marks = sorted(beats_m[bid]["marks"].items(), key=lambda kv: kv[1])
        for name, off in marks:
            t = min(vdur - 0.05, start + off + a.after)
            p = outdir / f"{bid}_{name}.png"
            grab(video, t, p)
            tiles.append((p, f"{bid}/{name}  t={t:.2f}s"))
        t = min(vdur - 0.05, start + dur)
        p = outdir / f"{bid}_@end.png"
        grab(video, t, p)
        tiles.append((p, f"{bid}/@end  t={t:.2f}s"))

    # contact sheet
    from PIL import Image, ImageDraw
    cols = 3 if len(tiles) > 2 else len(tiles)
    gap, label_h = 8, 34
    tw = (1600 - gap * (cols + 1)) // cols
    probe = Image.open(tiles[0][0])
    th = round(tw * probe.height / probe.width)
    rows = -(-len(tiles) // cols)
    sheet = Image.new("RGB", (1600, rows * (th + label_h + gap) + gap), (24, 24, 24))
    d = ImageDraw.Draw(sheet)
    fnt = font(22)
    for i, (png, label) in enumerate(tiles):
        r, c = divmod(i, cols)
        x, y = gap + c * (tw + gap), gap + r * (th + label_h + gap)
        im = Image.open(png).convert("RGB").resize((tw, th), Image.LANCZOS)
        sheet.paste(im, (x, y))
        d.rectangle([x - 1, y - 1, x + tw, y + th], outline=(70, 70, 70))
        d.text((x + 4, y + th + 4), label, fill=(255, 255, 0), font=fnt)
    sheet_path = BUILD / "qa" / f"{sid}_sheet.png"
    sheet.save(sheet_path)

    # timing summary
    total_beats = sum(tb["duration"] for tb in timing["beats"])
    print(f"[qa] {sid}: video {vdur:.2f}s (timing log {timing['total']:.2f}s), "
          f"sum of beat durations {total_beats:.2f}s, non-narrated {vdur - total_beats:.2f}s")
    prev_end, prev_id = 0.0, "<start>"
    gaps = 0
    for tb in timing["beats"]:
        if tb["start"] - prev_end > 2.0:
            gaps += 1
            print(f"[qa] GAP {tb['start'] - prev_end:.2f}s silence between {prev_id} and {tb['id']} "
                  f"({prev_end:.2f}s -> {tb['start']:.2f}s)")
        prev_end, prev_id = tb["start"] + tb["duration"], tb["id"]
    if vdur - prev_end > 2.0:
        gaps += 1
        print(f"[qa] GAP {vdur - prev_end:.2f}s silence after {prev_id} until end of scene")
    if not gaps:
        print("[qa] no silent gaps > 2 s")
    print(f"[qa] {len(tiles)} frames -> {outdir}\n[qa] contact sheet: {sheet_path}")


if __name__ == "__main__":
    main()

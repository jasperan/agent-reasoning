"""Palette, fonts, size scale and text helpers for the whole video.

Font choice
-----------
Computer Modern Unicode (CMU) OTF files are registered *process-locally* with
``manimpango.register_font`` (AddFontResourceEx FR_PRIVATE on Windows, fontconfig on
Linux), so nothing is installed system-wide. ``SERIF`` is then the family name
"CMU Serif" and ``Text(..., font=SERIF)`` renders Computer Modern, matching MathTex.

CMU directory resolution order:
  1. env ``CMU_FONT_DIR``
  2. ``kpsewhich cmunrm.otf`` (any TeX Live / MiKTeX install on PATH)
  3. well-known directories per OS (Debian ``fonts-cmu``, TeX Live, MiKTeX)
  4. "CMU Serif" already installed system-wide (``manimpango.list_fonts()``)
  5. LOUD stderr warning and fallback to an available serif (Times New Roman,
     DejaVu Serif, ...). The family name is kept in ``SERIF`` so scene code never changes.

MONO: ``EXPLAINER_MONO_FONT`` env, else "Consolas" on Windows, else the first available
of DejaVu Sans Mono / Liberation Mono / Noto Sans Mono.

``SERIF_SOURCE`` / ``MONO_SOURCE`` describe how each font was resolved (printed by doctor.py).
"""
from __future__ import annotations

import glob
import os
import shutil
import subprocess
import sys
from pathlib import Path

from manim import *  # noqa: F401,F403
from manim import (BLACK, WHITE, GREY_B, GREY_D, Text, MathTex, Tex, NORMAL,
                   BOLD, ITALIC, ManimColor)

# ---------------------------------------------------------------- palette
BG = "#000000"
DOC = "#F0AC5F"      # documents, embedded copies, "the old way"
ROW = "#58C4DD"      # rows / tables; canonical facts stored once
PROJ = "#5CD0B3"     # the proposed / final answer, projections
HOT = "#FC6255"      # cost, rewrites, failure, warnings
GRAPH = "#9A72AC"    # graph projection, edges
HILITE = "#FFFF00"   # emphasis, "today" markers
INK = "#FFFFFF"
MUTED = "#BBBBBB"
FAINT = "#444444"
PANEL = "#111111"    # card / panel fill

# ---------------------------------------------------------------- font discovery
_STYLE_FILES = {
    (False, False): "cmunrm.otf",   # regular
    (True, False): "cmunbx.otf",    # bold
    (False, True): "cmunti.otf",    # italic
    (True, True): "cmunbi.otf",     # bold italic
}
_CMU_REL = "texmf-dist/fonts/opentype/public/cm-unicode"


def _list_fonts() -> set:
    try:
        import manimpango
        return set(manimpango.list_fonts())
    except Exception:
        return set()


def _has_cmu(d: Path) -> bool:
    return (d / "cmunrm.otf").is_file()


def _find_cmu_dir():
    """Return (Path | None, source description)."""
    env = os.environ.get("CMU_FONT_DIR")
    if env:
        if _has_cmu(Path(env)):
            return Path(env), "env CMU_FONT_DIR"
        print(f"[theme] WARNING: CMU_FONT_DIR={env} has no cmunrm.otf; continuing search",
              file=sys.stderr)
    kpse = shutil.which("kpsewhich")
    if kpse:
        for args in (["cmunrm.otf"], ["-format=opentype fonts", "cmunrm.otf"]):
            try:
                out = subprocess.run([kpse, *args], capture_output=True, text=True,
                                     timeout=30).stdout.strip().splitlines()
            except Exception:
                out = []
            if out and Path(out[0]).is_file():
                return Path(out[0]).parent, "kpsewhich"
    cands: list[str] = []
    if sys.platform == "win32":
        la = os.environ.get("LOCALAPPDATA", "")
        cands += glob.glob(f"C:/texlive/*/{_CMU_REL}")
        if la:
            cands += [f"{la}/Programs/MiKTeX/fonts/opentype/public/cm-unicode",
                      f"{la}/MiKTeX/fonts/opentype/public/cm-unicode"]
        cands += ["C:/Program Files/MiKTeX/fonts/opentype/public/cm-unicode"]
    else:
        cands += ["/usr/share/fonts/opentype/cmu",
                  f"/usr/share/texlive/{_CMU_REL}",
                  "/usr/share/texmf/fonts/opentype/public/cm-unicode"]
        cands += sorted(glob.glob(f"/usr/local/texlive/*/{_CMU_REL}"), reverse=True)
        cands += [str(Path.home() / ".fonts"), str(Path.home() / ".local/share/fonts")]
    for c in cands:
        if _has_cmu(Path(c)):
            return Path(c), f"known dir {c}"
    return None, ""


def _pick_serif_fallback() -> str:
    have = _list_fonts()
    for f in ("Times New Roman", "DejaVu Serif", "Liberation Serif", "Noto Serif", "Georgia"):
        if f in have:
            return f
    return "serif"


def _resolve_mono():
    env = os.environ.get("EXPLAINER_MONO_FONT")
    if env:
        return env, "env EXPLAINER_MONO_FONT"
    if sys.platform == "win32":
        return "Consolas", "windows default"
    have = _list_fonts()
    for f in ("DejaVu Sans Mono", "Liberation Mono", "Noto Sans Mono"):
        if f in have:
            return f, "system font"
    print("[theme] WARNING: no DejaVu/Liberation/Noto mono font found; using 'monospace' "
          "(apt install fonts-dejavu)", file=sys.stderr)
    return "monospace", "generic fallback"


# Registered LAZILY: every privately registered font costs ~0.6 s on each uncached Text()
# on Windows (Pango re-enumerates them per call), so only styles a scene actually uses get
# registered. Regular is always registered.
CMU_DIR, SERIF_SOURCE = _find_cmu_dir()
_registered: set = set()
FONTS_OK = True
SERIF = "CMU Serif"

if CMU_DIR is None:
    if "CMU Serif" in _list_fonts():
        SERIF_SOURCE = "system-installed CMU Serif"
    else:
        FONTS_OK = False
        SERIF = _pick_serif_fallback()
        SERIF_SOURCE = f"FALLBACK {SERIF}"
        print("[theme] WARNING: CMU Serif not found (set CMU_FONT_DIR, install TeX Live, or "
              f"`apt install fonts-cmu`); falling back to '{SERIF}' - text will not match MathTex",
              file=sys.stderr)

MONO, MONO_SOURCE = _resolve_mono()


def _ensure_font(bold: bool = False, italic: bool = False) -> None:
    global FONTS_OK, SERIF, SERIF_SOURCE
    key = (bold, italic)
    if key in _registered or CMU_DIR is None or SERIF != "CMU Serif":
        return
    _registered.add(key)
    try:
        import manimpango
        path = CMU_DIR / _STYLE_FILES[key]
        if not (path.exists() and manimpango.register_font(str(path))):
            raise RuntimeError(f"register_font failed for {path}")
    except Exception as e:
        FONTS_OK = False
        SERIF = _pick_serif_fallback()
        SERIF_SOURCE = f"FALLBACK {SERIF}"
        print(f"[theme] WARNING: CMU fonts unavailable ({e}); falling back to '{SERIF}'",
              file=sys.stderr)


_ensure_font()

# ---------------------------------------------------------------- sizes
TITLE = 64
HEADING = 44
BODY = 32
LABEL = 26
SMALL = 22

# safe area (subtitles live below y = -3.4)
SAFE_X = 6.6
SAFE_TOP = 3.6
SAFE_BOTTOM = -3.4


# ---------------------------------------------------------------- helpers
def T(text, size=BODY, color=INK, weight=NORMAL, slant=NORMAL, **kw):
    """Serif (Computer Modern) Text."""
    _ensure_font(weight == BOLD, slant == ITALIC)
    return Text(text, font=SERIF, font_size=size, color=color,
                weight=weight, slant=slant, **kw)


def Mono(text, size=SMALL, color=INK, **kw):
    """Monospace Text for code and identifiers."""
    return Text(text, font=MONO, font_size=size, color=color, **kw)


def Tx(*tex, size=BODY, color=INK, **kw):
    """MathTex wrapper. ``size`` is a Manim font_size."""
    return MathTex(*tex, font_size=size, color=color, **kw)

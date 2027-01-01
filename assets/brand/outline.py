"""Turn text into SVG paths, so the brand files look the same with or without Geist installed."""

from functools import cache
from pathlib import Path
from xml.sax.saxutils import quoteattr

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

FONTS = Path(__file__).parent / "fonts"


@cache
def _font(name):
    font = TTFont(FONTS / f"{name}.ttf")
    return font, font.getGlyphSet(), font.getBestCmap(), font["head"].unitsPerEm


def width(text, size, font="Geist-Regular", tracking=0.0):
    _, glyphs, cmap, upm = _font(font)
    return sum(glyphs[cmap[ord(c)]].width * size / upm + tracking * size for c in text)


def text(x, y, content, size, fill, font="Geist-Regular", anchor="start", tracking=0.0):
    """One <path> for a line of text. ``y`` is the baseline, ``tracking`` is in em."""
    _, glyphs, cmap, upm = _font(font)
    x -= {"start": 0, "middle": 0.5, "end": 1}[anchor] * width(content, size, font, tracking)
    scale = size / upm
    pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
    for char in content:
        glyph = glyphs[cmap[ord(char)]]
        glyph.draw(TransformPen(pen, (scale, 0, 0, -scale, x, y)))
        x += glyph.width * scale + tracking * size
    return f'<path fill="{fill}" d={quoteattr(pen.getCommands())}/>'

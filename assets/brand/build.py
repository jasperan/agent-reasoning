# /// script
# requires-python = ">=3.10"
# dependencies = ["fonttools>=4.50", "resvg-py>=0.2"]
# ///
"""Build the brand files from the mark: wordmarks, favicons and the social card.

uv run assets/brand/build.py
"""

import struct
from pathlib import Path

import resvg_py
from outline import text, width

HERE = Path(__file__).parent
INK = "#0e1013"
DARK = {"fg": "#e9eaee", "quiet": "#a3a9b8", "amber": "#e0a253"}
LIGHT = {"fg": "#14171c", "quiet": "#59606e", "amber": "#a8690f"}

# Two paths leave one point, take different routes and meet again. Together they draw a plus.
# The grid is 16 units and every edge is on it, so the mark stays sharp at 16 px.
REASONED = "M1 8V5H5V1H11V5H15V8H13V7H9V3H7V7H3V8Z"
DIRECT = "M1 8V11H5V15H11V11H15V8H13V9H9V13H7V9H3V8Z"


def mark(x, y, size, theme):
    return (
        f'<g transform="translate({x} {y}) scale({size / 16})">'
        f'<path fill="{theme["amber"]}" d="{REASONED}"/>'
        f'<path fill="{theme["fg"]}" d="{DIRECT}"/></g>'
    )


def svg(w, h, body, label="agent-reasoning"):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:g}" height="{h:g}" '
        f'viewBox="0 0 {w:g} {h:g}" role="img" aria-label="{label}">{body}</svg>\n'
    )


def wordmark(theme):
    font, size, tracking, start = "Geist-Medium", 51, -0.03, 74
    w = round(start + width("agent-reasoning", size, font, tracking) + 4)
    name = text(start, 45.5, "agent-reasoning", size, theme["fg"], font, tracking=tracking)
    return svg(w, 64, mark(0, 0, 64, theme) + name)


def social_card():
    mono, edge = "GeistMono-Medium", 80
    model, strategy, size, tracking = "qwen3.5:4b", "+auto", 134, -0.045
    split = edge - 6 + width(model, size, mono, tracking)
    name = text(edge + 90, 121, "agent-reasoning", 56, DARK["fg"], "Geist-Medium", tracking=-0.025)
    return svg(
        1280,
        640,
        f'<rect width="1280" height="640" fill="{INK}"/>'
        + mark(edge - 5, 62, 80, DARK)
        + name
        + text(edge - 6, 348, model, size, DARK["fg"], mono, tracking=tracking)
        + text(split, 348, strategy, size, DARK["amber"], mono, tracking=tracking)
        + text(edge, 482, "Add a reasoning strategy to any", 54, DARK["fg"], tracking=-0.02)
        + text(edge, 550, "Ollama model by changing its name.", 54, DARK["fg"], tracking=-0.02),
        "qwen3.5:4b+auto. Add a reasoning strategy to any Ollama model by changing its name.",
    )


def png(source, size=None):
    return bytes(resvg_py.svg_to_bytes(svg_string=source, width=size, height=size))


def ico(images):
    """Pack {size: png bytes} into one .ico file."""
    offset, head, body = 6 + 16 * len(images), struct.pack("<3H", 0, 1, len(images)), b""
    for size, data in images.items():
        head += struct.pack("<4B2H2I", size, size, 0, 0, 1, 32, len(data), offset + len(body))
        body += data
    return head + body


def main():
    for name, theme in (("dark", DARK), ("light", LIGHT)):
        (HERE / f"mark-{name}.svg").write_text(svg(16, 16, mark(0, 0, 16, theme)))
        (HERE / f"wordmark-{name}.svg").write_text(wordmark(theme))

    tile = svg(16, 16, f'<rect width="16" height="16" fill="{INK}"/>' + mark(0, 0, 16, DARK))
    (HERE / "favicon.svg").write_text(tile)
    (HERE / "favicon.ico").write_bytes(ico({n: png(tile, n) for n in (16, 32, 48)}))

    # Phones crop icons to a circle or a rounded square, so these leave more room at the edge.
    icon = svg(24, 24, f'<rect width="24" height="24" fill="{INK}"/>' + mark(4, 4, 16, DARK))
    (HERE / "apple-touch-icon.png").write_bytes(png(icon, 180))
    for n in (192, 512):
        (HERE / f"icon-{n}.png").write_bytes(png(icon, n))

    card = social_card()
    (HERE / "social-card.svg").write_text(card)
    (HERE / "social-card.png").write_bytes(png(card))


if __name__ == "__main__":
    main()

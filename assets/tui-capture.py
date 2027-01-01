# /// script
# requires-python = ">=3.10"
# dependencies = ["pyte>=0.8.2", "fonttools>=4.50", "resvg-py>=0.2"]
# ///
"""Drive a terminal program and save what it shows as a sharp, font-independent picture.

Every assets/tui-* picture and gif/arena_mode.gif comes from this script running the real program:

    uv run assets/tui-capture.py assets/tui-chat.json

A scenario is a JSON file: the command, the terminal size, and steps that press keys,
wait for text to appear, and take snapshots or record a GIF (needs ffmpeg).
A step can set the "speed" a recording is played back at, and "play_in" fits a wait of any
length into that many seconds. Glyphs are written as outlines, so the picture looks the
same on a machine without the font. Set CAPTURE_FONT_DIR to a folder holding
GeistMono-Regular.ttf and GeistMono-Bold.ttf (https://github.com/vercel/geist-font).
"""

import argparse
import codecs
import fcntl
import json
import os
import pty
import re
import select
import signal
import struct
import subprocess
import sys
import tempfile
import termios
import time
from pathlib import Path

import pyte
import resvg_py
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

INK = "#0e1013"
TEXT = "#e9eaee"
EDGE = "#262b33"
ANSI = {
    "black": "#14171c",
    "red": "#d9776c",
    "green": "#8fb58a",
    "brown": "#e0a253",
    "blue": "#7d94ab",
    "magenta": "#a3a9b8",
    "cyan": "#7d94ab",
    "white": "#e9eaee",
}
KEYS = {
    "enter": "\r",
    "tab": "\t",
    "esc": "\x1b",
    "up": "\x1b[A",
    "down": "\x1b[B",
    "pgup": "\x1b[5~",
    "ctrl+c": "\x03",
    "ctrl+g": "\x07",
    "space": " ",
}
CELL_W, CELL_H, FONT_SIZE, PAD = 9, 20, 15, 18
# pyte misreads private sequences such as "CSI > 4 ; 2 m" as colours.
PRIVATE_CSI = re.compile(r"\x1b\[[<>=?][0-9;:]*[ -/]*[a-zA-Z]")
KEPT_PRIVATE = re.compile(r"\x1b\[\?(?:25|7|6)[hl]")


class Screen(pyte.Screen):
    """pyte's screen plus the xterm sequences that full-screen programs use to redraw less."""

    last = " "

    def draw(self, data):
        super().draw(data)
        self.last = data[-1:] or self.last

    def repeat(self, count=1):
        self.draw(self.last * (count or 1))

    def back_tab(self, count=1):
        for _ in range(count or 1):
            self.cursor.x = max((t for t in self.tabstops if t < self.cursor.x), default=0)

    def _scroll(self, method, count):
        x, y = self.cursor.x, self.cursor.y
        self.cursor.y = self.margins.top if self.margins else 0
        method(count or 1)
        self.cursor.x, self.cursor.y = x, y

    def scroll_up(self, count=1):
        self._scroll(self.delete_lines, count)

    def scroll_down(self, count=1):
        self._scroll(self.insert_lines, count)


class Stream(pyte.Stream):
    csi = {
        **pyte.Stream.csi,
        "b": "repeat",
        "Z": "back_tab",
        "S": "scroll_up",
        "T": "scroll_down",
    }
    events = pyte.Stream.events | {"repeat", "back_tab", "scroll_up", "scroll_down"}


class Terminal:
    """A child process attached to a pseudo-terminal and an emulated screen."""

    def __init__(self, command, cols, rows, env=None, cwd=None):
        self.screen = Screen(cols, rows)
        self.stream = Stream(self.screen)
        self.decoder = codecs.getincrementaldecoder("utf-8")("replace")
        self.pending = ""
        self.film = None
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
            if cwd:
                os.chdir(cwd)
            full_env = {**os.environ, "TERM": "xterm-256color", "COLORTERM": "truecolor"}
            full_env.pop("NO_COLOR", None)
            full_env.update({k: os.path.expandvars(v) for k, v in (env or {}).items()})
            os.execvpe("bash", ["bash", "-c", f"exec {command}"], full_env)
        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))

    def pump(self, seconds):
        """Read output for ``seconds``; return False once the program has exited."""
        end = time.monotonic() + seconds
        while (left := end - time.monotonic()) > 0:
            if self.film:
                left = min(left, self.film.expose(self.screen))
            if not select.select([self.fd], [], [], left)[0]:
                continue
            try:
                data = os.read(self.fd, 65536)
            except OSError:
                return False
            if not data:
                return False
            text = self.pending + self.decoder.decode(data)
            cut = text.rfind("\x1b")
            self.pending = ""
            if cut >= 0 and len(text) - cut < 32 and not re.search(r"[a-zA-Z~\\\x07]", text[cut:]):
                text, self.pending = text[:cut], text[cut:]
            self.stream.feed(
                PRIVATE_CSI.sub(lambda m: m[0] if KEPT_PRIVATE.match(m[0]) else "", text)
            )
        return True

    def press(self, key):
        os.write(self.fd, KEYS.get(key, key).encode())

    def text(self):
        return "\n".join(self.screen.display)

    def wait(self, pattern, timeout):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            alive = self.pump(0.1)
            if re.search(pattern, self.text()):
                return
            if not alive:
                break
        raise SystemExit(f"Never saw {pattern!r}. Last screen:\n{self.text()}")

    def close(self):
        for sig in (signal.SIGTERM, signal.SIGKILL):
            try:
                os.kill(self.pid, sig)
            except ProcessLookupError:
                break
            if not self.pump(2):
                break
        os.close(self.fd)
        os.waitpid(self.pid, 0)


def colour(value, default):
    if value == "default":
        return default
    if value in ANSI:
        return ANSI[value]
    if value.startswith("bright"):
        return ANSI.get(value.removeprefix("bright"), default)
    return f"#{value}"


class Glyphs:
    """Outlines for the characters a picture uses, each defined once."""

    def __init__(self):
        folder = os.environ.get("CAPTURE_FONT_DIR")
        if not folder:
            raise SystemExit("Set CAPTURE_FONT_DIR to the folder with GeistMono-Regular.ttf")
        fallback = Path("/usr/share/fonts/truetype/dejavu")
        self.fonts = {
            bold: [
                TTFont(Path(folder) / f"GeistMono-{'Bold' if bold else 'Regular'}.ttf"),
                TTFont(fallback / f"DejaVuSansMono{'-Bold' if bold else ''}.ttf"),
            ]
            for bold in (False, True)
        }
        self.ids = {}
        self.defs = []

    def use(self, char, bold):
        key = (char, bold)
        if key not in self.ids:
            self.ids[key] = f"g{len(self.ids)}"
            self.defs.append(f'<path id="{self.ids[key]}" d="{self._outline(char, bold)}"/>')
        return self.ids[key]

    def _outline(self, char, bold):
        for font in self.fonts[bold]:
            name = font.getBestCmap().get(ord(char))
            if name:
                break
        else:
            print(f"No font has {char!r} (U+{ord(char):04X}), left blank", file=sys.stderr)
            return ""
        glyphs = font.getGlyphSet()
        scale = FONT_SIZE / font["head"].unitsPerEm
        shift = (CELL_W - glyphs[name].width * scale) / 2
        pen = SVGPathPen(glyphs, ntos=lambda n: f"{n:.2f}".rstrip("0").rstrip("."))
        glyphs[name].draw(TransformPen(pen, (scale, 0, 0, -scale, shift, 15)))
        return pen.getCommands()


# Line drawing is drawn, not typeset, so borders join up: (left, right, up, down).
LINES = {
    "─": (1, 1, 0, 0),
    "│": (0, 0, 1, 1),
    "┌": (0, 1, 0, 1),
    "┐": (1, 0, 0, 1),
    "└": (0, 1, 1, 0),
    "┘": (1, 0, 1, 0),
    "├": (0, 1, 1, 1),
    "┤": (1, 0, 1, 1),
    "┬": (1, 1, 0, 1),
    "┴": (1, 1, 1, 0),
    "┼": (1, 1, 1, 1),
    "━": (2, 2, 0, 0),
    "┃": (0, 0, 2, 2),
}
ARCS = {"╭": (1, 1), "╮": (-1, 1), "╰": (1, -1), "╯": (-1, -1)}
EIGHTHS = {c: (i + 1) / 8 for i, c in enumerate("▁▂▃▄▅▆▇█")}
LEFT_EIGHTHS = {c: (8 - i) / 8 for i, c in enumerate("█▉▊▋▌▍▎▏")}


def drawn(char, x, y, fill):
    """SVG for box-drawing and block characters, or None for ordinary text."""
    mx, my = x + CELL_W / 2, y + CELL_H / 2
    if char in LINES:
        left, right, up, down = LINES[char]
        d = ""
        if left or right:
            d += f"M{x if left else mx} {my}H{x + CELL_W if right else mx}"
        if up or down:
            d += f"M{mx} {y if up else my}V{y + CELL_H if down else my}"
        weight = 1.2 * max(left, right, up, down)
        return f'<path d="{d}" stroke="{fill}" stroke-width="{weight}" fill="none"/>'
    if char in ARCS:
        dx, dy = ARCS[char]
        ex, ey = (x + CELL_W if dx > 0 else x), (y + CELL_H if dy > 0 else y)
        d = f"M{mx} {ey}V{my + dy * 4}Q{mx} {my} {mx + dx * 4} {my}H{ex}"
        return f'<path d="{d}" stroke="{fill}" stroke-width="1.2" fill="none"/>'
    if char in EIGHTHS:
        h = CELL_H * EIGHTHS[char]
        return f'<path d="M{x} {y + CELL_H - h}h{CELL_W}v{h}h-{CELL_W}z" fill="{fill}"/>'
    if char in LEFT_EIGHTHS:
        w = CELL_W * LEFT_EIGHTHS[char]
        return f'<path d="M{x} {y}h{w}v{CELL_H}h-{w}z" fill="{fill}"/>'
    if char in "░▒▓":
        opacity = 0.25 * ("░▒▓".index(char) + 1)
        return (
            f'<path d="M{x} {y}h{CELL_W}v{CELL_H}h-{CELL_W}z" fill="{fill}" opacity="{opacity}"/>'
        )
    return None


def svg(screen, label):
    """Render an emulated screen as an SVG document."""
    glyphs = Glyphs()
    width, height = screen.columns * CELL_W + 2 * PAD, screen.lines * CELL_H + 2 * PAD
    back, front = [], []
    for row in range(screen.lines):
        y = PAD + row * CELL_H
        group, group_fill = [], None
        for col in range(screen.columns):
            cell = screen.buffer[row][col]
            fg, bg = colour(cell.fg, TEXT), colour(cell.bg, INK)
            if cell.reverse:
                fg, bg = bg, fg
            x = PAD + col * CELL_W
            if bg != INK:
                back.append(f'<path d="M{x} {y}h{CELL_W}v{CELL_H}h-{CELL_W}z" fill="{bg}"/>')
            if not cell.data.strip():
                continue
            shape = drawn(cell.data, x, y, fg)
            if shape:
                front.append(shape)
                continue
            if fg != group_fill:
                if group:
                    front.append(f'<g fill="{group_fill}">{"".join(group)}</g>')
                group, group_fill = [], fg
            glyph = glyphs.use(cell.data[0], cell.bold)
            group.append(f'<use href="#{glyph}" x="{x}" y="{y}"/>')
        if group:
            front.append(f'<g fill="{group_fill}">{"".join(group)}</g>')
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" aria-label="{label}">'
        f"<title>{label}</title><defs>{''.join(glyphs.defs)}</defs>"
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="10" '
        f'fill="{INK}" stroke="{EDGE}"/>'
        f'<g shape-rendering="crispEdges">{"".join(back)}</g>{"".join(front)}</svg>\n'
    )


class Film:
    """Pictures of the screen at a steady rate, played back ``speed`` times faster."""

    FPS = 12

    def __init__(self, label):
        self.label = label
        self.speed = 1
        self.due = time.monotonic()
        self.frames = []  # [picture, number of ticks it stays]

    def expose(self, screen):
        """Take the pictures that are due; return the seconds until the next one."""
        late = self.due - time.monotonic()
        if late <= 0:
            tick = self.speed / self.FPS
            ticks = 1 + int(-late / tick)
            self.due += ticks * tick
            picture = svg(screen, self.label)
            if self.frames and self.frames[-1][0] == picture:
                self.frames[-1][1] += ticks
            else:
                self.frames.append([picture, ticks])
        return max(0.001, self.due - time.monotonic())

    def set_speed(self, speed):
        self.speed = speed
        self.due = min(self.due, time.monotonic() + speed / self.FPS)

    def squeeze(self, start, seconds):
        """Play the pictures from ``start`` on in ``seconds``, however long the run took."""
        part = self.frames[start:]
        scale = seconds * self.FPS / max(1, sum(ticks for _, ticks in part))
        for frame in part:
            frame[1] *= scale

    def save(self, path, width):
        with tempfile.TemporaryDirectory() as folder:
            script = ""
            for i, (picture, ticks) in enumerate(self.frames):
                image = resvg_py.svg_to_bytes(svg_string=picture, width=width, background=INK)
                Path(folder, f"{i:05}.png").write_bytes(bytes(image))
                script += f"file {i:05}.png\nduration {ticks / self.FPS:.4f}\n"
            # The last picture is named twice because ffmpeg ignores the last duration.
            Path(folder, "list.txt").write_text(script + f"file {len(self.frames) - 1:05}.png\n")
            palette = "split[a][b];[a]palettegen=max_colors=64[p]"
            palette += ";[b][p]paletteuse=dither=none:diff_mode=rectangle"
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-i", f"{folder}/list.txt"]
                + ["-vf", f"fps={self.FPS},format=rgb24,{palette}", path],
                check=True,
            )


def run(scenario, folder):
    term = Terminal(
        scenario["command"],
        scenario.get("cols", 120),
        scenario.get("rows", 35),
        scenario.get("env"),
        scenario.get("cwd"),
    )
    film = Film(scenario.get("label", "Terminal recording"))
    try:
        for step in scenario["steps"]:
            if "record" in step:  # true starts or resumes, false pauses
                film.due = time.monotonic()
                term.film = film if step["record"] else None
            if "speed" in step:
                film.set_speed(step["speed"])
            if "wait" in step:
                start = len(film.frames)
                term.wait(step["wait"], step.get("timeout", 60))
                if "play_in" in step:
                    film.squeeze(start, step["play_in"])
            for key in step.get("press", []):
                term.press(key)
                term.pump(0.08)
            for char in step.get("type", ""):
                term.press(char)
                term.pump(step.get("pace", 0.02))
            term.pump(step.get("sleep", 0))
            if "snapshot" in step:
                path = folder / step["snapshot"]
                picture = svg(term.screen, step.get("label", "Terminal screenshot"))
                if path.suffix == ".txt":
                    path.write_text(term.text() + "\n")
                elif path.suffix == ".png":
                    image = resvg_py.svg_to_bytes(svg_string=picture, width=step.get("width", 1600))
                    path.write_bytes(bytes(image))
                else:
                    path.write_text(picture)
                print(path)
    finally:
        term.film = None
        term.close()
    if film.frames:
        path = folder / scenario["film"]
        film.save(path, scenario.get("width", 1200))
        print(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("scenario", type=Path)
    parser.add_argument("--out", type=Path, help="Folder for snapshots (default: the scenario's)")
    args = parser.parse_args()
    run(json.loads(args.scenario.read_text()), args.out or args.scenario.parent)


if __name__ == "__main__":
    sys.exit(main())

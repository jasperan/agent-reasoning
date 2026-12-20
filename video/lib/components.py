"""Reusable mobjects with a consistent 3b1b look. All colors come from theme.

Every class is a VGroup (or Group) with documented attributes. Nothing here
uses text below font_size 20. Positions are *not* set; place them yourself and
keep content inside the safe area (|x| <= 6.6, -3.4 <= y <= 3.6).
"""
from __future__ import annotations

import re
from typing import Callable, Sequence

import numpy as np
from manim import (
    VGroup, Group, VMobject, Rectangle, RoundedRectangle, Circle, Ellipse, Arc, Line,
    DashedLine, Dot, Polygon, Axes, ValueTracker, Text, Square, Arrow, AnimationGroup,
    FadeIn, Write, Create, FadeOut, ORIGIN, UP, DOWN, LEFT, RIGHT, UL, UR, DL, DR, PI, DEGREES,
    BLACK, WHITE, NORMAL, BOLD, interpolate_color, ManimColor, always_redraw, Polygram,
)
from manim import Indicate as _StockIndicate

from .theme import (
    BG, DOC, ROW, PROJ, HOT, GRAPH, HILITE, INK, MUTED, FAINT, PANEL, SERIF, MONO,
    TITLE, HEADING, BODY, LABEL, SMALL, SAFE_X, SAFE_TOP, SAFE_BOTTOM, T, Mono, Tx,
)

__all__ = [
    "ChapterCard", "play_chapter_card", "SectionHeader", "DocCard", "MiniDoc", "doc_crowd",
    "RowTable", "Knob", "KnobPanel", "CostChart", "CodeBlock", "Chip", "Stamp",
    "DBCylinder", "Terminal", "ConsumerIcon", "mono_block", "Indicate",
]

CODE_GREY = "#8A8A8A"


# ======================================================================= indicate
def _is_panel(m) -> bool:
    """Opaque filled shape big enough to carry text: card, chip, code panel, table cell, knob face."""
    return (isinstance(m, (Polygram, Arc)) and m.get_fill_opacity() >= 0.5
            and m.width * m.height >= 0.25)


class Indicate(_StockIndicate):
    """Stock Indicate (scale pulse + colour), without flooding opaque panels.

    Stock Indicate set_color()s the whole target, so a card/chip/code panel turns into a solid
    block of the highlight colour and its text disappears for the length of the pulse. When the
    target contains such panels, only their borders take the colour; otherwise it behaves as stock.
    """

    def create_target(self):
        target = self.mobject.copy()
        target.scale(self.scale_factor)
        panels = [m for m in target.get_family() if _is_panel(m)]
        if panels:
            for p in panels:
                p.set_stroke(color=self.color)
        else:
            target.set_color(self.color)
        return target


# ======================================================================= helpers
def mono_block(lines: Sequence[str], font_size: float = 20, color=INK, line_spacing: float = 0.9):
    """One Pango Text for all lines (consistent baselines/indentation).

    Returns (text, cells) where cells[i][j] is the glyph of character j on line i
    (None for whitespace). Colour a character range with ``_paint``.
    """
    text = Mono("\n".join(lines), font_size, color, line_spacing=line_spacing)
    glyphs = list(text.submobjects)
    k, cells = 0, []
    for ln in lines:
        row = []
        for ch in ln:
            if ch.isspace():
                row.append(None)
            else:
                row.append(glyphs[k])
                k += 1
        cells.append(row)
    if k != len(glyphs):  # pragma: no cover - font with ligatures
        raise RuntimeError("mono_block: glyph/char mismatch (ligature font?)")
    return text, cells


def _btext(text: str, size: float, color=INK, weight=NORMAL):
    """Serif Text whose vertical placement is baseline-consistent.

    Returns (mob, dy). A temporary '|' strut gives every string the same bbox height;
    place with ``mob.move_to([x, y + dy, 0], aligned_edge=LEFT)`` (y = em-box centre).
    """
    m = T(text + "|", size, color, weight=weight)
    full_cy = m.get_center()[1]
    m.remove(m.submobjects[-1])
    return m, m.get_center()[1] - full_cy


def _paint(cells_row, a: int, b: int, color):
    for g in cells_row[a:b]:
        if g is not None:
            g.set_color(color)


def _line_group(cells_row) -> VGroup:
    return VGroup(*[g for g in cells_row if g is not None])


def _panel(width, height, color=FAINT, fill=PANEL, radius=0.15, stroke=2.0, fill_opacity=1.0):
    return RoundedRectangle(corner_radius=radius, width=width, height=height,
                            stroke_color=color, stroke_width=stroke,
                            fill_color=fill, fill_opacity=fill_opacity)


# ======================================================================= chapter card
class ChapterCard(VGroup):
    """Centered kicker + big title + thin rule.

    Attributes: kicker (Text, MUTED), title (Text, INK), rule (Line, color).
    """

    def __init__(self, kicker: str, title: str, color=PROJ):
        super().__init__()
        self.kicker = T(kicker, LABEL, MUTED)
        self.title = T(title, TITLE, INK)
        if self.title.width > 12.4:
            self.title.scale_to_fit_width(12.4)
        self.rule = Line(LEFT, RIGHT, color=color, stroke_width=4)
        self.rule.set_width(min(self.title.width + 0.6, 12.4))
        self.title.move_to(ORIGIN)
        self.kicker.next_to(self.title, UP, buff=0.45)
        self.rule.next_to(self.title, DOWN, buff=0.35)
        self.add(self.kicker, self.title, self.rule)


def play_chapter_card(scene, kicker: str, title: str, hold: float = 1.2, color=PROJ) -> ChapterCard:
    """Fade in kicker, write title, draw rule, hold, fade everything out (~hold + 2.6 s)."""
    card = ChapterCard(kicker, title, color)
    scene.play(FadeIn(card.kicker, shift=DOWN * 0.2), run_time=0.5)
    scene.play(Write(card.title), run_time=1.0)
    scene.play(Create(card.rule), run_time=0.5)
    scene.wait(hold)
    scene.play(FadeOut(card), run_time=0.6)
    return card


# ======================================================================= section header
class SectionHeader(VGroup):
    """Small top-left header: kicker line (INK) over a MUTED subtitle line.

    SectionHeader("Part 2 of 6 · Topic", "Optional context line")
    Attributes: title, subtitle. Placed with its top-left corner at (-6.6, 3.6).
    """

    def __init__(self, kicker: str, subtitle: str = "", color=INK):
        super().__init__()
        self.title = T(kicker, LABEL, color)
        self.subtitle = T(subtitle, SMALL, MUTED) if subtitle else VGroup()
        self.subtitle.next_to(self.title, DOWN, buff=0.12, aligned_edge=LEFT)
        self.add(self.title, self.subtitle)
        self.move_to(np.array([-SAFE_X, SAFE_TOP, 0]), aligned_edge=UL)


# ======================================================================= doc card
_STR_RE = re.compile(r'^".*"$')


class DocCard(VGroup):
    """JSON-like document card.

    DocCard([("_id", "1042"), ("name", '"Ada"')], title="advisor", color=DOC)
    Values are shown verbatim (quote strings yourself). Keys are painted in `color`,
    string values in INK, numbers/others in MUTED-white.

    Attributes: panel, title_mob (or None), text (the Text), n_fields.
    Accessors: line(key) -> VGroup of glyphs for that whole line; value(key) -> VGroup of
    the value glyphs; key_mob(key). Index by key (str) or row number (int).
    """

    def __init__(self, fields: Sequence[tuple[str, str]], title: str | None = None,
                 color=DOC, font_size: float = 22, width: float | None = None):
        super().__init__()
        self.fields = [(str(k), str(v)) for k, v in fields]
        lines = ["{"]
        spans = []  # per field: (key_a, key_b, val_a, val_b) in line coords
        for i, (k, v) in enumerate(self.fields):
            comma = "," if i < len(self.fields) - 1 else ""
            head = f'  "{k}": '
            lines.append(head + v + comma)
            spans.append((2, 2 + len(k) + 2, len(head), len(head) + len(v)))
        lines.append("}")
        text, cells = mono_block(lines, font_size, INK)
        _paint(cells[0], 0, 1, color)
        _paint(cells[-1], 0, 1, color)
        self._lines = {}
        self._vals = {}
        self._keys = {}
        for i, ((k, v), (ka, kb, va, vb)) in enumerate(zip(self.fields, spans), start=1):
            _paint(cells[i], ka, kb, color)
            _paint(cells[i], va, vb, INK if _STR_RE.match(v) else MUTED if not v.strip('-0123456789.').strip() == '' else MUTED)
            self._lines[k] = _line_group(cells[i])
            self._vals[k] = VGroup(*[g for g in cells[i][va:vb] if g is not None])
            self._keys[k] = VGroup(*[g for g in cells[i][ka:kb] if g is not None])
        self._order = [k for k, _ in self.fields]
        pad = 0.28
        w = max(text.width + 2 * pad, width or 0)
        h = text.height + 2 * pad
        self.panel = _panel(w, h, color, PANEL, 0.12, 2.5)
        text.move_to(self.panel).align_to(self.panel, LEFT).shift(RIGHT * pad)
        self.text = text
        self.add(self.panel, text)
        self.title_mob = None
        if title:
            self.title_mob = T(title, SMALL, color)
            self.title_mob.next_to(self.panel, UP, buff=0.12, aligned_edge=LEFT)
            self.add(self.title_mob)
        self.n_fields = len(self.fields)

    def _key(self, key):
        return self._order[key] if isinstance(key, int) else key

    def line(self, key) -> VGroup:
        """Glyphs of the whole `"key": value,` line."""
        return self._lines[self._key(key)]

    def value(self, key) -> VGroup:
        """Glyphs of the value only."""
        return self._vals[self._key(key)]

    def key_mob(self, key) -> VGroup:
        """Glyphs of the quoted key only."""
        return self._keys[self._key(key)]


# ======================================================================= mini doc
class MiniDoc(VGroup):
    """Tiny document glyph (page with two text lines), cheap enough for thousands.

    MiniDoc(color=DOC, stripe=None, width=0.22). `stripe` = optional colour of a header
    band (e.g. mark a copy of a hot value with HOT). Attributes: page, stripe_mob.
    """

    def __init__(self, color=DOC, stripe=None, width: float = 0.22):
        super().__init__()
        h = width * 1.3
        self.page = Rectangle(width=width, height=h, stroke_color=color, stroke_width=1.2,
                              fill_color=color, fill_opacity=0.18)
        self.add(self.page)
        self.stripe_mob = None
        if stripe is not None:
            self.stripe_mob = Rectangle(width=width, height=h * 0.28, stroke_width=0,
                                        fill_color=stripe, fill_opacity=0.95)
            self.stripe_mob.align_to(self.page, UP).align_to(self.page, LEFT)
            self.add(self.stripe_mob)
        else:
            ln = Line(LEFT * width * 0.32, RIGHT * width * 0.32, stroke_color=color,
                      stroke_width=1.2, stroke_opacity=0.9)
            self.add(ln.copy().shift(UP * h * 0.15), ln.copy().shift(DOWN * h * 0.08))


def doc_crowd(n: int, cols: int, color=DOC, width: float = 0.22, gap: float = 0.1,
              stripe=None) -> VGroup:
    """Grid of n MiniDocs (row-major), centered at ORIGIN."""
    docs = VGroup(*[MiniDoc(color, stripe, width) for _ in range(n)])
    docs.arrange_in_grid(rows=int(np.ceil(n / cols)), cols=cols, buff=gap)
    return docs.move_to(ORIGIN)


# ======================================================================= row table
class RowTable(VGroup):
    """Relational table.

    RowTable(["id","name"], [["1","Ada"],["2","Bo"]], col_widths=None, header_color=ROW, font_size=22)
    Attributes: frame, header_cells (list), cells (list of lists), n_rows, n_cols.
    Accessors: cell(r, c) (r = data row, 0-based), row(r) -> VGroup, col(c), header_cell(c),
    row_rect(r, color=HILITE) -> highlight rectangle around data row r.
    """

    def __init__(self, columns: Sequence[str], rows: Sequence[Sequence[str]],
                 col_widths: Sequence[float] | None = None, header_color=ROW,
                 font_size: float = 22):
        super().__init__()
        self.n_cols, self.n_rows = len(columns), len(rows)
        hb = [_btext(str(c), font_size, header_color, BOLD) for c in columns]
        cb = [[_btext(str(v), font_size, INK) for v in r] for r in rows]
        self.header_cells = [m for m, _ in hb]
        self.cells = [[m for m, _ in r] for r in cb]
        self._dy = {id(m): d for m, d in hb + [x for r in cb for x in r]}
        padx, pady = 0.25, 0.14
        row_h = font_size / 22 * 0.62
        if col_widths is None:
            col_widths = [max([self.header_cells[j].width] + [r[j].width for r in self.cells]) + 2 * padx
                          for j in range(self.n_cols)]
        self.col_widths = list(col_widths)
        self.row_h = row_h
        W, H = sum(self.col_widths), row_h * (self.n_rows + 1)
        self.frame = _panel(W, H, header_color, PANEL, 0.1, 2.5)
        self.frame.move_to(ORIGIN)
        self.add(self.frame)
        x0, y0 = -W / 2, H / 2
        xs = np.concatenate([[0], np.cumsum(self.col_widths)])
        self.rules = VGroup()
        self.rules.add(Line([x0, y0 - row_h, 0], [x0 + W, y0 - row_h, 0],
                            stroke_color=header_color, stroke_width=2))
        for i in range(1, self.n_rows):
            y = y0 - row_h * (i + 1)
            self.rules.add(Line([x0, y, 0], [x0 + W, y, 0], stroke_color=FAINT, stroke_width=1))
        for j in range(1, self.n_cols):
            self.rules.add(Line([x0 + xs[j], y0, 0], [x0 + xs[j], y0 - H, 0],
                                stroke_color=FAINT, stroke_width=1))
        self.add(self.rules)
        for j, m in enumerate(self.header_cells):
            m.move_to([x0 + xs[j] + padx, y0 - row_h / 2 + self._dy[id(m)], 0], aligned_edge=LEFT)
            self.add(m)
        for i, r in enumerate(self.cells):
            for j, m in enumerate(r):
                m.move_to([x0 + xs[j] + padx, y0 - row_h * (i + 1.5) + self._dy[id(m)], 0], aligned_edge=LEFT)
                self.add(m)

    def cell(self, r: int, c: int):
        return self.cells[r][c]

    def row(self, r: int) -> VGroup:
        return VGroup(*self.cells[r])

    def col(self, c: int) -> VGroup:
        return VGroup(*[r[c] for r in self.cells])

    def header_cell(self, c: int):
        return self.header_cells[c]

    def row_rect(self, r: int, color=HILITE) -> Rectangle:
        rect = Rectangle(width=self.frame.width - 0.06, height=self.row_h - 0.04,
                         stroke_color=color, stroke_width=3, fill_color=color, fill_opacity=0.12)
        rect.move_to([self.frame.get_center()[0],
                      self.frame.get_top()[1] - self.row_h * (r + 1.5), 0])
        return rect


# ======================================================================= knob
class Knob(VGroup):
    """270-degree dial (min at lower-left, max at lower-right) with ticks and needle.

    Knob(label, value=0.5, hot=False, caption=None)
    Attributes: tracker (ValueTracker 0..1), heat (ValueTracker 0..1; 1 = red glow),
    label_mob, caption_mob, hub.
    Methods: set_value(v) -> animation; set_hot(flag=True) -> animation (caption_mob turns HOT
    with the heat). Radius is fixed (~0.7); scale the *whole* knob with
    .scale() freely (geometry follows the bezel).
    """
    R = 0.7
    START = 225 * DEGREES
    SPAN = -270 * DEGREES

    def __init__(self, label: str, value: float = 0.5, hot: bool = False,
                 caption: str | None = None, color=INK):
        super().__init__()
        R = self.R
        self.tracker = ValueTracker(value)
        self.heat = ValueTracker(1.0 if hot else 0.0)
        self._base = color
        self.bezel = Circle(radius=R + 0.12, stroke_width=0, fill_color=PANEL, fill_opacity=1)
        self.glow = Circle(radius=R + 0.14, stroke_color=HOT, stroke_width=0, stroke_opacity=0.35)
        self.track = Arc(radius=R, start_angle=self.START, angle=self.SPAN,
                         stroke_color=FAINT, stroke_width=7)
        self.fill_arc = Arc(radius=R, start_angle=self.START, angle=-1e-3,
                            stroke_color=color, stroke_width=7)
        ticks = VGroup()
        for i in range(11):
            a = self.START + self.SPAN * i / 10
            d = np.array([np.cos(a), np.sin(a), 0])
            ticks.add(Line(d * (R + 0.16), d * (R + (0.26 if i % 5 == 0 else 0.21)),
                           stroke_color=MUTED, stroke_width=2))
        self.ticks = ticks
        self.needle = Line(ORIGIN, UP * R * 0.78, stroke_color=color, stroke_width=5)
        self.hub = Circle(radius=0.11, stroke_width=0, fill_color=color, fill_opacity=1)
        self.label_mob, dl = _btext(label, LABEL, INK)
        dial = VGroup(self.bezel, self.glow, self.track, self.fill_arc, ticks, self.needle, self.hub)
        ly = self.bezel.get_bottom()[1] - 0.42
        self.label_mob.move_to([0, ly + dl, 0])
        parts = [dial, self.label_mob]
        self.caption_mob = None
        if caption:
            self.caption_mob, dc = _btext(caption, SMALL, MUTED)
            self.caption_mob.move_to([0, ly - 0.44 + dc, 0])
            parts.append(self.caption_mob)
        self.add(*parts)
        self._dial = dial
        self._scale0 = self.bezel.width
        self._sync()
        self.fill_arc.add_updater(lambda m: self._sync())

    # all geometry derives from tracker/heat; hub centre/bezel size give position/scale
    def _sync(self):
        c = self.bezel.get_center()
        s = self.bezel.width / self._scale0
        v = float(np.clip(self.tracker.get_value(), 0.0, 1.0))
        h = float(np.clip(self.heat.get_value(), 0.0, 1.0))
        col = interpolate_color(ManimColor(self._base), ManimColor(HOT), h)
        a = self.START + self.SPAN * v
        R = self.R * s
        d = np.array([np.cos(a), np.sin(a), 0])
        self.needle.put_start_and_end_on(c, c + d * R * 0.78)
        self.needle.set_stroke(color=col)
        self.hub.set_fill(col).move_to(c)
        arc = Arc(radius=R, start_angle=self.START, angle=min(self.SPAN * v, -1e-3),
                  arc_center=c)
        self.fill_arc.set_points(arc.get_points())
        self.fill_arc.set_stroke(color=col, width=7 * s)
        self.glow.set_stroke(width=16 * h * s)
        if self.caption_mob is not None:
            self.caption_mob.set_color(interpolate_color(ManimColor(MUTED), ManimColor(HOT), h))

    def set_value(self, v: float):
        """Animation: move the needle to v (0..1)."""
        return self.tracker.animate.set_value(v)

    def set_hot(self, flag: bool = True):
        """Animation: fade the red glow / red needle in or out."""
        return self.heat.animate.set_value(1.0 if flag else 0.0)


class KnobPanel(VGroup):
    """A row of knobs with caller-supplied names.

    KnobPanel(["Diversity", "Read/write", "Locality"],
              [(0.8, "many shapes", False), (0.9, "read-heavy", False), (0.2, "scattered", True)])
    Each setting = (value 0..1, caption or None, hot bool); one per label.
    Attributes: knobs (list of Knob). Methods: knob(i), set_all(settings) -> AnimationGroup.
    """

    def __init__(self, labels: Sequence[str], settings: Sequence[tuple[float, str | None, bool]]):
        super().__init__()
        assert len(labels) == len(settings), "KnobPanel needs one setting per label"
        self.knobs = [Knob(lab, v, hot, cap) for lab, (v, cap, hot) in zip(labels, settings)]
        self.add(*self.knobs)
        self.arrange(RIGHT, buff=1.1, aligned_edge=UP)

    def knob(self, i: int) -> Knob:
        return self.knobs[i]

    def set_all(self, settings, run_time: float = 1.0):
        anims = []
        for k, (v, _cap, hot) in zip(self.knobs, settings):
            anims += [k.set_value(v), k.set_hot(hot)]
        return AnimationGroup(*anims, lag_ratio=0.0, run_time=run_time)


# ======================================================================= cost chart
class CostChart(VGroup):
    """Axes with a DOC cost curve and a PROJ cost curve (+ optional break-even).

    CostChart(x_label, y_label, x_range, y_range, doc_fn, proj_fn, breakeven_x=None,
              log_x=False, doc_label="embedded", proj_label="projected",
              x_length=7.0, y_length=4.0, legend="right")
    x_range = (lo, hi) in real units (with log_x=True both must be > 0; ticks at powers of ten).
    y_range = (lo, hi). Curves are clipped where they leave y_range.
    Attributes: axes, doc_curve, proj_curve, x_label_mob, y_label_mob, legend,
    breakeven (VGroup of dashed line, dot, label) or None.
    Methods: pt(x, y) -> scene point; curve_point(which, x); marker(x, label, color=HILITE).
    """

    def __init__(self, x_label, y_label, x_range, y_range, doc_fn: Callable, proj_fn: Callable,
                 breakeven_x: float | None = None, log_x: bool = False,
                 doc_label: str = "embedded", proj_label: str = "projected",
                 x_length: float = 7.0, y_length: float = 4.0, legend: str = "right"):
        super().__init__()
        self.log_x = log_x
        self.doc_fn, self.proj_fn = doc_fn, proj_fn
        lo, hi = x_range[0], x_range[1]
        ylo, yhi = y_range[0], y_range[1]
        self._u = (lambda x: np.log10(x)) if log_x else (lambda x: x)
        self._x = (lambda u: 10 ** u) if log_x else (lambda u: u)
        ulo, uhi = self._u(lo), self._u(hi)
        axis_cfg = dict(color=MUTED, stroke_width=3, include_ticks=False, include_tip=True,
                        tip_width=0.18, tip_height=0.18)
        self.axes = Axes(x_range=[ulo, uhi, 1], y_range=[ylo, yhi, (yhi - ylo)],
                         x_length=x_length, y_length=y_length, axis_config=axis_cfg)
        self.add(self.axes)
        if log_x:  # tick labels at powers of ten
            ticks = VGroup()
            for k in range(int(np.ceil(ulo)), int(np.floor(uhi)) + 1):
                p = self.axes.c2p(k, ylo)
                ticks.add(Line(p, p + DOWN * 0.1, stroke_color=MUTED, stroke_width=2),
                          Tx(f"10^{{{k}}}", size=SMALL, color=MUTED).move_to(p + DOWN * 0.38))
            self.ticks = ticks
            self.add(ticks)
        self.x_label_mob = T(x_label, LABEL, MUTED)
        self.x_label_mob.next_to(self.axes.x_axis, DOWN, buff=1.3 if log_x else 0.75, aligned_edge=RIGHT)
        self.y_label_mob = T(y_label, LABEL, MUTED)
        self.y_label_mob.next_to(self.axes.y_axis, UP, buff=0.18, aligned_edge=LEFT)
        self.y_label_mob.shift(LEFT * 0.0)
        self.add(self.x_label_mob, self.y_label_mob)

        self.doc_curve = self._curve(doc_fn, DOC, ulo, uhi, ylo, yhi)
        self.proj_curve = self._curve(proj_fn, PROJ, ulo, uhi, ylo, yhi)
        self.add(self.doc_curve, self.proj_curve)

        # legend (right of axes, top)
        def leg(lbl, col):
            return VGroup(Line(LEFT * 0.25, RIGHT * 0.25, stroke_color=col, stroke_width=5),
                          T(lbl, LABEL, col)).arrange(RIGHT, buff=0.2)
        self.legend = VGroup(leg(doc_label, DOC), leg(proj_label, PROJ)).arrange(
            DOWN, aligned_edge=LEFT, buff=0.22)
        if legend == "inside":  # top-left inside the plot; use when curves rise to the right
            self.legend.next_to(self.axes.c2p(ulo, yhi), DR, buff=0.25)
        else:  # "right": beside the axes (needs ~2.4 units of free space)
            self.legend.next_to(self.axes.c2p(uhi, yhi), RIGHT, buff=0.15, aligned_edge=UP)
            self.legend.shift(DOWN * 0.1)
        self.add(self.legend)

        self.breakeven = None
        if breakeven_x is not None:
            yb = doc_fn(breakeven_x)
            p, pb = self.pt(breakeven_x, yb), self.pt(breakeven_x, ylo)
            line = DashedLine(pb, p, stroke_color=HILITE, stroke_width=3, dash_length=0.1)
            dot = Dot(p, radius=0.09, color=HILITE)
            lab = T("break-even", LABEL, HILITE).next_to(pb, DOWN, buff=0.12 if not log_x else 0.75)
            lab.set_stroke(BLACK, 8, background=True)
            self.breakeven = VGroup(line, dot, lab)
            self.add(self.breakeven)

    def _curve(self, fn, color, ulo, uhi, ylo, yhi):
        us = np.linspace(ulo, uhi, 400)
        ys = np.array([fn(self._x(u)) for u in us], dtype=float)
        ok = (ys >= ylo) & (ys <= yhi)
        if not ok.any():
            raise ValueError("curve is entirely outside y_range")
        # keep the longest contiguous run
        best, cur = (0, 0), None
        for i, f in enumerate(ok):
            if f and cur is None:
                cur = i
            if (not f or i == len(ok) - 1) and cur is not None:
                end = i + 1 if f else i
                if end - cur > best[1] - best[0]:
                    best = (cur, end)
                cur = None
        pts = [self.axes.c2p(u, y) for u, y in zip(us[best[0]:best[1]], ys[best[0]:best[1]])]
        m = VMobject(stroke_color=color, stroke_width=5, fill_opacity=0)
        m.set_points_as_corners(pts)
        m.make_smooth()
        return m

    def pt(self, x: float, y: float):
        """Scene point for data coordinates (x in real units)."""
        return self.axes.c2p(self._u(x), y)

    def curve_point(self, which: str, x: float):
        fn = self.doc_fn if which == "doc" else self.proj_fn
        return self.pt(x, fn(x))

    def marker(self, x: float, label: str, color=HILITE) -> VGroup:
        """Dashed vertical guide at x with a label above the plot (e.g. "today")."""
        top = self.axes.c2p(self._u(x), self.axes.y_range[1])
        bot = self.axes.c2p(self._u(x), self.axes.y_range[0])
        guide = DashedLine(bot, top, stroke_color=color, stroke_width=3, dash_length=0.1)
        lab = T(label, LABEL, color).next_to(top, UP, buff=0.12)
        lab.set_stroke(BLACK, 8, background=True)
        return VGroup(guide, lab)


# ======================================================================= code block
_KW = {
    "sql": "select from where group by order having join left right inner outer on as and or not "
           "in is null create table view insert into values update set delete connect start with "
           "fetch first rows only limit distinct union all case when then else end json_object "
           "json_arrayagg json_value json_table graph_table match columns returning "
           "primary key references duality using alter index true false".split(),
    "js": "const let var function return if else for while await async new import from export "
          "true false null db".split(),
    "json": [],
    "python": "from import as def return if elif else for while in not and or is None True False "
              "class with try except yield lambda".split(),
}


def _tokenize(line: str, lang: str):
    """Yield (start, end, color). Minimal highlighter."""
    spans = []
    kws = {k for k in _KW.get(lang, [])}
    cm = {"sql": r"--.*$", "js": r"//.*$", "json": r"(?!x)x", "python": r"#.*$"}[lang]
    pat = re.compile(rf"(?P<c>{cm})|(?P<s>'[^']*'|\"[^\"]*\"|`[^`]*`)|(?P<n>\b\d+(?:\.\d+)?\b)|(?P<w>[A-Za-z_$][\w$]*)")
    for m in pat.finditer(line):
        kind = m.lastgroup
        a, b = m.span()
        if kind == "c":
            spans.append((a, b, CODE_GREY))
        elif kind == "s":
            is_key = lang in ("json", "js") and line[b:].lstrip().startswith(":")
            spans.append((a, b, ROW if is_key else DOC))
        elif kind == "n":
            spans.append((a, b, PROJ))
        elif kind == "w":
            w = m.group()
            if w.lower() in kws if lang == "sql" else w in kws:
                spans.append((a, b, ROW if lang != "sql" else PROJ))
            elif w.startswith("$"):
                spans.append((a, b, GRAPH))
    return spans


class CodeBlock(VGroup):
    """Dark rounded panel with syntax-colored monospace code.

    CodeBlock(["select name", "  from advisors"], lang="sql", font_size=20, title=None)
    lang in {"sql","js","json","python"}. Attributes: panel, text, n_lines, title_mob (None without title).
    Accessors: line(i) -> VGroup of glyphs (0-based); highlight(i, j=None, color=HILITE) ->
    Rectangle behind/around lines i..j inclusive (line i alone if j is None; add it yourself,
    optionally .set_z_index below text); chars(i, a, b) -> VGroup of glyphs [a, b) of line i.
    title: small MUTED serif caption above the panel's top-left (part of the group).
    """

    def __init__(self, lines: Sequence[str], lang: str = "sql", font_size: float = 20,
                 color=FAINT, title: str | None = None):
        super().__init__()
        assert lang in ("sql", "js", "json", "python"), lang
        lines = list(lines)
        self.lines_src = lines
        text, cells = mono_block(lines, font_size, INK)
        for i, ln in enumerate(lines):
            for a, b, col in _tokenize(ln, lang):
                _paint(cells[i], a, b, col)
        self.text, self._cells = text, cells
        pad = 0.28
        self.panel = _panel(text.width + 2 * pad, text.height + 2 * pad, color, "#0B0B0B", 0.12, 2.0)
        text.move_to(self.panel).align_to(self.panel, LEFT).shift(RIGHT * pad)
        self.add(self.panel, text)
        self.n_lines = len(lines)
        self.title_mob = None
        if title is not None:
            self.title_mob = T(title, LABEL, MUTED)
            self.title_mob.next_to(self.panel, UP, buff=0.12, aligned_edge=LEFT)
            self.add(self.title_mob)

    def line(self, i: int) -> VGroup:
        return _line_group(self._cells[i])

    def chars(self, i: int, a: int, b: int) -> VGroup:
        return VGroup(*[g for g in self._cells[i][a:b] if g is not None])

    def highlight(self, i: int, j: int | None = None, color=HILITE) -> Rectangle:
        g = VGroup(*[self.line(k) for k in range(i, (i if j is None else j) + 1)])
        rect = Rectangle(width=self.panel.width - 0.2, height=g.height + 0.16,
                         stroke_color=color, stroke_width=2, fill_color=color, fill_opacity=0.14)
        rect.move_to(g).set_x(self.panel.get_center()[0])
        return rect


# ======================================================================= chip / stamp
class Chip(VGroup):
    """Pill label. Chip("SQL/JSON", PROJ, filled=False). Attributes: box, label.

    fade_to(alpha): scale stroke/fill/label opacity from their construction values (0 = invisible).
    Never use set_opacity on a Chip (it fills the box solid).
    """

    def __init__(self, text: str, color=PROJ, filled: bool = False, font_size: float = SMALL):
        super().__init__()
        self.label, dy = _btext(text, font_size, BLACK if filled else color)
        h = font_size / 22 * 0.56
        self.box = RoundedRectangle(corner_radius=h / 2, width=self.label.width + 0.5, height=h,
                                    stroke_color=color, stroke_width=2.5,
                                    fill_color=color, fill_opacity=1.0 if filled else 0.1)
        self.label.move_to(self.box.get_center() + UP * dy)
        self.add(self.box, self.label)
        self._base_stroke = float(self.box.get_stroke_opacity())
        self._base_fill = float(self.box.get_fill_opacity())
        glyphs = self.label.family_members_with_points()
        self._base_label = float(glyphs[0].get_fill_opacity()) if glyphs else 1.0

    def fade_to(self, alpha: float):
        self.box.set_stroke(opacity=self._base_stroke * alpha)
        self.box.set_fill(opacity=self._base_fill * alpha)
        self.label.set_fill(opacity=self._base_label * alpha)
        self.label.set_stroke(opacity=self._base_label * alpha)
        return self


class Stamp(VGroup):
    """Bold rotated stamp: Stamp("WRITE AMPLIFICATION", HOT, size=36). Attributes: border, label."""

    def __init__(self, text: str, color=HOT, size: float = LABEL + 6, angle: float = -10 * DEGREES):
        super().__init__()
        self.label = T(text, size, color, weight=BOLD)
        pad = 0.22
        self.border = RoundedRectangle(corner_radius=0.08, width=self.label.width + 2 * pad + 0.1,
                                       height=self.label.height + 2 * pad,
                                       stroke_color=color, stroke_width=6)
        inner = RoundedRectangle(corner_radius=0.05, width=self.border.width - 0.18,
                                 height=self.border.height - 0.18, stroke_color=color, stroke_width=2)
        self.label.move_to(self.border)
        self.add(self.border, inner, self.label)
        self.rotate(angle)


# ======================================================================= db cylinder
class DBCylinder(VGroup):
    """Database cylinder with a label inside. DBCylinder("orders", color=ROW, width=1.8).

    height=None (default) makes the body tall enough for the label to sit under the rim at full
    font size. An explicit height is respected: a label that does not fit is shrunk, so wide,
    flat cylinders get tiny text. Multi-line labels: "Oracle\\nmern26".
    Attributes: body, top, label_mob.
    """

    def __init__(self, label: str = "", color=ROW, width: float = 1.8, height: float | None = None,
                 font_size: float = LABEL):
        super().__init__()
        ry = width * 0.14
        lab = None
        if label:
            lab = VGroup(*[T(s, font_size, INK) for s in label.split("\n")]).arrange(DOWN, buff=0.08)
            if lab.width > width - 0.2:
                lab.scale_to_fit_width(width - 0.2)
        if height is None:
            # rim band = h - 4.1*ry - 0.12 (see bot_y/rim_y below); keep 0.18 of air around the label
            height = max(1.6, (lab.height if lab is not None else 0.0) + 4.1 * ry + 0.3)
        w, h = width, height
        kw = dict(stroke_color=color, stroke_width=3)

        def half(y, up):  # half-ellipse across the full width centred at height y
            a = Arc(radius=1, start_angle=0 if up else PI, angle=PI, **kw)
            return a.stretch_to_fit_width(w).stretch_to_fit_height(ry).move_to([0, y, 0])

        fill_body = Rectangle(width=w, height=h - 2 * ry, stroke_width=0, fill_color=PANEL, fill_opacity=1)
        fill_bot = Ellipse(width=w, height=2 * ry, stroke_width=0, fill_color=PANEL,
                           fill_opacity=1).move_to([0, -h / 2 + ry, 0])
        sides = VGroup(Line([-w / 2, h / 2 - ry, 0], [-w / 2, -h / 2 + ry, 0], **kw),
                       Line([w / 2, h / 2 - ry, 0], [w / 2, -h / 2 + ry, 0], **kw))
        bottom = half(-h / 2 + ry - ry / 2, False)
        self.body = VGroup(fill_body, fill_bot, sides, bottom)
        self.top = Ellipse(width=w, height=2 * ry, fill_color=PANEL, fill_opacity=1,
                           **kw).move_to([0, h / 2 - ry, 0])
        self.mid = half(h / 2 - ry - ry / 2 - 0.0, False).shift(DOWN * ry * 1.1)
        self.mid.set_stroke(opacity=0.5, width=2)
        if lab is not None:
            # one Text per line, centre-aligned. Prefer the band below the rim line; if the
            # label does not fit there (flat/wide cylinders), centre it in the whole body
            # under the cap and drop the decorative rim so it never crosses the text.
            self.label_mob = lab
            bot_y = -h / 2 + ry + 0.04
            rim_y = self.mid.get_bottom()[1] - 0.08
            cap_y = h / 2 - 2 * ry - 0.06
            if self.label_mob.height <= rim_y - bot_y:
                top_y = rim_y
            else:
                top_y = cap_y
                self.mid.set_stroke(opacity=0)
                if self.label_mob.height > top_y - bot_y:
                    self.label_mob.scale_to_fit_height(top_y - bot_y)
            self.label_mob.move_to([0, (top_y + bot_y) / 2, 0])
        else:
            self.label_mob = VGroup()
        self.add(self.body, self.top, self.mid, self.label_mob)


# ======================================================================= terminal
class Terminal(VGroup):
    """Terminal window mock.

    Terminal(["$ sql -s demo", "SQL> select 1;", "1"], width=None, title="terminal")
    Lines starting with "$" or "SQL>" get a PROJ prompt; "--"/"#" lines are dimmed.
    Attributes: panel, bar, text. Accessor: line(i).
    """

    def __init__(self, lines: Sequence[str], width: float | None = None, title: str = "terminal",
                 font_size: float = 20):
        super().__init__()
        lines = list(lines)
        text, cells = mono_block(lines, font_size, INK)
        for i, ln in enumerate(lines):
            m = re.match(r"^(\$|SQL>|>>>|>)", ln)
            if m:
                _paint(cells[i], 0, m.end(), PROJ)
            elif ln.lstrip().startswith(("--", "#")):
                _paint(cells[i], 0, len(ln), CODE_GREY)
        self.text, self._cells = text, cells
        pad, bar_h = 0.28, 0.42
        w = max(text.width + 2 * pad, width or 0)
        h = text.height + 2 * pad + bar_h
        self.panel = _panel(w, h, MUTED, "#0B0B0B", 0.12, 2.0)
        self.bar = Rectangle(width=w - 0.04, height=bar_h, stroke_width=0, fill_color="#222222",
                             fill_opacity=1)
        self.bar.move_to(self.panel.get_top() + DOWN * (bar_h / 2 + 0.02))
        dots = VGroup(*[Dot(radius=0.06, color=c) for c in (HOT, DOC, PROJ)]).arrange(RIGHT, buff=0.12)
        dots.align_to(self.bar, LEFT).shift(RIGHT * 0.22).set_y(self.bar.get_center()[1])
        ttl = T(title, 20, MUTED).move_to(self.bar)
        text.move_to(self.panel).align_to(self.panel, LEFT).shift(RIGHT * pad)
        text.set_y(self.panel.get_center()[1] - bar_h / 2)
        self.add(self.panel, self.bar, dots, ttl, text)

    def line(self, i: int) -> VGroup:
        return _line_group(self._cells[i])


# ======================================================================= consumer icon
class ConsumerIcon(VGroup):
    """Small labelled consumer glyph.

    ConsumerIcon("dashboard") ; names: app, dashboard, api, report, search, ai, agent, iot, admin.
    Unknown names get a letter badge. Optional `label` overrides the caption; `color` the stroke.
    Attributes: glyph, label_mob.
    """

    def __init__(self, name: str, label: str | None = None, color=MUTED):
        super().__init__()
        n = name.lower()
        g = VGroup()
        ring = Circle(radius=0.42, stroke_color=color, stroke_width=2.5, fill_color=PANEL, fill_opacity=1)
        g.add(ring)
        kw = dict(stroke_color=color, stroke_width=2.5)
        if n == "dashboard":
            for i, hgt in enumerate([0.18, 0.34, 0.26]):
                g.add(Rectangle(width=0.1, height=hgt, stroke_width=0, fill_color=color,
                                fill_opacity=0.9).move_to([-0.17 + 0.17 * i, -0.16 + hgt / 2, 0]))
        elif n == "app":
            g.add(RoundedRectangle(corner_radius=0.05, width=0.3, height=0.52, **kw),
                  Dot([0, -0.18, 0], radius=0.025, color=color))
        elif n == "api":
            g.add(T("{ }", 26, color).move_to(ORIGIN))
        elif n == "report":
            g.add(Rectangle(width=0.34, height=0.44, **kw))
            for dy in (0.1, 0.0, -0.1):
                g.add(Line([-0.1, dy, 0], [0.1, dy, 0], **{**kw, "stroke_width": 1.8}))
        elif n == "search":
            g.add(Circle(radius=0.12, **kw).move_to([-0.04, 0.05, 0]),
                  Line([0.05, -0.04, 0], [0.17, -0.17, 0], **kw))
        elif n in ("ai", "agent"):
            pts = [np.array(p) for p in ([-0.17, 0.1, 0], [0.17, 0.12, 0], [0, -0.15, 0])]
            for a, b in ((0, 1), (1, 2), (0, 2)):
                g.add(Line(pts[a], pts[b], **{**kw, "stroke_width": 1.8}))
            for p in pts:
                g.add(Dot(p, radius=0.055, color=GRAPH))
        elif n == "iot":
            g.add(Circle(radius=0.05, **kw), Arc(radius=0.14, start_angle=-0.6, angle=1.2, **kw),
                  Arc(radius=0.24, start_angle=-0.6, angle=1.2, **kw))
        elif n == "admin":
            g.add(Circle(radius=0.09, **kw).move_to([0, 0.08, 0]),
                  Arc(radius=0.2, start_angle=0, angle=PI, **kw).move_to([0, -0.12, 0]))
        else:
            g.add(T(name[:1].upper(), 30, color))
        self.glyph = g
        self.label_mob = T(label or name, SMALL, MUTED)
        self.label_mob.next_to(g, DOWN, buff=0.14)
        self.add(g, self.label_mob)

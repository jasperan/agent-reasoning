"""Visuals shown by more than one scene. Orchestrator-owned; scenes import with

    from lib import *
    from scenes._shared import *

Colour roles (project): ROW query/base model, DOC one LLM call, PROJ final answer/accepted/winner,
HOT pruned/failed/cost/below-baseline, GRAPH structure/strategy tag, HILITE emphasis/best path.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *  # noqa: E402,F401,F403
from manim import (  # noqa: E402  (names lib does not re-export; none override lib's Indicate)
    DecimalNumber, RegularPolygon, ArcBetweenPoints,
)

__all__ = ["model_name", "call_pill", "call_dot", "CallMeter", "motto", "shape_icon",
           "thought_node", "connect", "HBars", "SHAPE_NAMES"]

SHAPE_NAMES = ["line", "tree", "loop", "talk", "tool"]


# ------------------------------------------------------------------ the model name string
def model_name(base: str = "gemma3:270m", tag: str | None = None, size: float = 40):
    """Mono string `base+tag`: base ROW, '+' HILITE, tag GRAPH.

    attrs: base, plus, tag (glyph VGroups; plus/tag are None without a tag). Without a tag only the base is drawn.
    One Text (monospace glyphs) coloured per part; base/plus/tag are VGroups of its glyphs (animate those, e.g. FadeIn(m.tag)). Centred at ORIGIN.
    """
    line = base + ("+" + tag if tag else "")
    text, cells = mono_block([line], size, INK)
    g = VGroup(text)
    nb = len(base)
    glyphs = lambda a, b_: VGroup(*[c for c in cells[0][a:b_] if c is not None])
    base_g = glyphs(0, nb)
    base_g.set_color(ROW)
    plus_g = tag_g = None
    if tag:
        plus_g = glyphs(nb, nb + 1)
        plus_g.set_color(HILITE)
        tag_g = glyphs(nb + 1, len(line))
        tag_g.set_color(GRAPH)
    g.move_to(ORIGIN)
    g.base, g.plus, g.tag = base_g, plus_g, tag_g
    return g


# ------------------------------------------------------------------ one LLM call
def call_pill(label: str = "call", font_size: float = SMALL):
    """A filled DOC pill = one request to the model. (a Chip; use .fade_to for opacity)"""
    return Chip(label, DOC, filled=True, font_size=font_size)


def call_dot(width: float = 0.34, height: float = 0.2):
    """Tiny label-less DOC block = one call, for trees and loops where a text pill is too big."""
    r = RoundedRectangle(corner_radius=height / 2, width=width, height=height,
                         stroke_width=0, fill_color=DOC, fill_opacity=1.0)
    return r


class CallMeter(VGroup):
    """`LLM calls  N` counter driven by a ValueTracker.

    CallMeter(label="LLM calls", cap=None, font_size=LABEL). attrs: tracker, label_mob, number.
    set_to(n, run_time=...) -> animation (use inside b.play / self.play).  `cap`: the number turns HOT
    when it exceeds cap. The number is left-anchored to the label, so it grows rightward.
    """

    def __init__(self, label: str = "LLM calls", cap: float | None = None, font_size: float = LABEL,
                 start: float = 0.0, color=DOC):
        super().__init__()
        self.tracker = ValueTracker(start)
        self.cap = cap
        self.label_mob = T(label, font_size, MUTED)
        self.number = DecimalNumber(start, num_decimal_places=0, font_size=font_size * 1.6, color=color,
                                    )
        self.number.next_to(self.label_mob, RIGHT, buff=0.25)
        self._base_color = color

        def upd(m):
            v = self.tracker.get_value()
            m.set_value(round(v))
            m.set_color(HOT if (self.cap is not None and round(v) > self.cap) else self._base_color)
            m.next_to(self.label_mob, RIGHT, buff=0.25)
            return m
        self.number.add_updater(upd)
        self.add(self.label_mob, self.number)

    def set_to(self, n: float, run_time: float = 0.6):
        return self.tracker.animate(run_time=run_time).set_value(n)


# ------------------------------------------------------------------ motto
def motto(text: str, size: float = HEADING):
    """Section motto: SERIF italic HILITE, one line, scaled to fit 12 units."""
    m = T(text, size, HILITE, slant=ITALIC)
    if m.width > 12.0:
        m.scale_to_fit_width(12.0)
    return m


# ------------------------------------------------------------------ five control-flow shapes
def shape_icon(kind: str, color_a=ROW, color_b=GRAPH, scale: float = 1.0):
    """Icon for one control-flow shape, about 1.7 wide x 1.2 tall, centred at ORIGIN.

    kind in SHAPE_NAMES: line (four dots in a chain), tree (root, 2, 4), loop (circular arrow),
    talk (two speech bubbles), tool (hex nut).  attrs: none; plain VGroup.
    """
    g = VGroup()
    if kind == "line":
        dots = [Dot([x, 0, 0], radius=0.11, color=color_a) for x in (-0.75, -0.25, 0.25, 0.75)]
        for a, b in zip(dots[:-1], dots[1:]):
            g.add(Line(a.get_right(), b.get_left(), color=color_b, stroke_width=3))
        g.add(*dots)
    elif kind == "tree":
        pts = {"r": [0, 0.5, 0], "a": [-0.5, 0, 0], "b": [0.5, 0, 0],
               "c": [-0.8, -0.5, 0], "d": [-0.2, -0.5, 0], "e": [0.2, -0.5, 0], "f": [0.8, -0.5, 0]}
        for p, ch in (("r", "a"), ("r", "b"), ("a", "c"), ("a", "d"), ("b", "e"), ("b", "f")):
            g.add(Line(pts[p], pts[ch], color=color_b, stroke_width=3))
        for k, p in pts.items():
            g.add(Dot(p, radius=0.1, color=color_a))
    elif kind == "loop":
        arc = Arc(radius=0.5, start_angle=PI / 2, angle=1.65 * PI, color=color_b, stroke_width=4)
        arc.add_tip(tip_length=0.2)
        g.add(arc, Dot([0, 0, 0], radius=0.09, color=color_a))
    elif kind == "talk":
        b1 = RoundedRectangle(corner_radius=0.15, width=0.95, height=0.55, stroke_color=color_a,
                              stroke_width=3, fill_opacity=0).move_to([-0.35, 0.2, 0])
        b2 = RoundedRectangle(corner_radius=0.15, width=0.95, height=0.55, stroke_color=color_b,
                              stroke_width=3, fill_opacity=0).move_to([0.35, -0.2, 0])
        g.add(b1, b2)
    elif kind == "tool":
        nut = RegularPolygon(6, radius=0.5, stroke_color=color_b, stroke_width=4).rotate(PI / 6)
        hole = Circle(radius=0.2, stroke_color=color_a, stroke_width=4)
        g.add(nut, hole)
    else:
        raise ValueError(kind)
    g.scale(scale)
    return g


# ------------------------------------------------------------------ tree drawing language
def thought_node(label: str = "", radius: float = 0.3, color=GRAPH, font_size: float = SMALL, filled=False):
    """Circle node with an optional short label centred inside (use '' for an empty node).

    attrs: circle, text (or None). Keep labels to <= 3 chars at radius 0.3 (font >= 20), or use
    a larger radius; longer labels belong beside the node.
    """
    c = Circle(radius=radius, stroke_color=color, stroke_width=3,
               fill_color=color if filled else PANEL, fill_opacity=0.9 if filled else 1.0)
    g = VGroup(c)
    g.circle, g.text = c, None
    if label:
        t = T(label, font_size, INK if not filled else BLACK).move_to(c)
        g.add(t)
        g.text = t
    return g


def connect(a, b, color=GRAPH, width: float = 3.0):
    """Edge between two nodes' circles: a Line from a's boundary to b's boundary (drawn behind: z_index -1).

    The edge is a plain Line (it does not follow later moves of a or b): build the tree in its final
    position, or recreate the edge.
    """
    ca, cb = a.get_center(), b.get_center()
    d = cb - ca
    n = d / np.linalg.norm(d)
    ra = getattr(a, "circle", a).width / 2
    rb = getattr(b, "circle", b).width / 2
    ln = Line(ca + n * ra, cb - n * rb, color=color, stroke_width=width)
    ln.set_z_index(-1)
    return ln


def _decimals(fmt: str) -> int:
    import re as _re
    m = _re.search(r"\.(\d+)f", fmt)
    return int(m.group(1)) if m else 0


# ------------------------------------------------------------------ horizontal ranked bars
class HBars(VGroup):
    """Horizontal bar chart used by the accuracy, seconds and calls charts (always this orientation).

    HBars(rows, vmax=100, bar_len=6.0, row_h=0.5, label_size=LABEL, fmt="{:.1f}", num_column=True)
      num_column: True puts all numbers in one column right of the full-scale end (no clash with baselines);
      False puts each number at its bar end (use for the seconds and calls charts)
      rows: list of (label, value, color). Row 0 is the top row. Everything is centred horizontally
      on the origin of construction. The group is pre-centred so labels + full-scale bars + number
      column are centred on x=0 (the bounding box at zero bar width is NOT: do not move_to it; shift by
      the axis x if you must move it). Add it to the scene before growing bars (updaters only run in-scene).
    attrs: labels[i] (Text, right-aligned at the bar origin), bars[i] (Rectangle), nums[i] (DecimalNumber),
      trackers[i] (ValueTracker, the current displayed value), origin_x (x of the bar baseline at build time),
      axis (Line at the bar baseline).
    methods:
      grow(i, run_time=...) -> animation: fades the label in and grows bar i to rows[i] value.
      grow_all(run_time=..., lag=0.15) -> animation.
      set_value(i, v, run_time) -> animation (re-animate one bar).
      dim(i, alpha=0.35, run_time) -> animation fading row i (bar updaters otherwise reset opacity each frame).
      recolor(i, color) -> immediate colour change (bar + number); use before grow or between.
      x_at(v) -> scene x coordinate of value v on the current position (for baselines).
      baseline(v, color=HILITE, label=None) -> DashedLine (+ label Text) group spanning all rows at x_at(v)
        (build after the final placement of the chart).
    """

    def __init__(self, rows, vmax: float = 100.0, bar_len: float = 6.0, row_h: float = 0.5,
                 label_size: float = LABEL, fmt: str = "{:.1f}", suffix: str = "", label_gap: float = 0.2,
                 num_size: float = LABEL, num_column: bool = True):
        super().__init__()
        self.rows, self.vmax, self.bar_len, self.row_h, self.fmt, self.suffix = rows, vmax, bar_len, row_h, fmt, suffix
        self.num_column = num_column
        self.colors = [r[2] for r in rows]
        n = len(rows)
        bar_h = min(0.34, row_h * 0.68)
        top = (n - 1) * row_h / 2
        self.labels, self.bars, self.nums, self.trackers = [], [], [], []
        self.alphas = [ValueTracker(1.0) for _ in rows]
        # the baseline x is fixed relative to the group by an invisible anchor
        self.anchor = Dot([0, 0, 0], radius=0.0001, fill_opacity=0).set_stroke(opacity=0)
        self.add(self.anchor)
        self.axis = Line([0, top + row_h * 0.45, 0], [0, -top - row_h * 0.45, 0], color=FAINT, stroke_width=2)
        self.add(self.axis)
        for i, (label, value, color) in enumerate(rows):
            y = top - i * row_h
            lab = T(label, label_size, INK)
            lab.move_to([-label_gap - lab.width / 2, y, 0])
            lab.set_opacity(0)
            tr = ValueTracker(0.0)
            bar = Rectangle(width=0.001, height=bar_h, stroke_width=0, fill_color=color, fill_opacity=0.95)
            bar.move_to([0.0005, y, 0])
            num = DecimalNumber(0, num_decimal_places=_decimals(fmt),
                                font_size=num_size, color=INK)
            num.set_opacity(0)

            def make_upd(i=i, y=y, tr=tr, bar=bar, num=num):
                def upd(_m):
                    ax = self.axis.get_center()[0]
                    ay = y + (self.axis.get_center()[1])
                    v = tr.get_value()
                    w = max(0.001, v / self.vmax * self.bar_len)
                    al = self.alphas[i].get_value()
                    nb = Rectangle(width=w, height=bar.height, stroke_width=0,
                                   fill_color=self.colors[i], fill_opacity=(0.95 * al) if v > 0 else 0)
                    nb.move_to([ax + w / 2, ay, 0])
                    bar.become(nb)
                    num.set_value(v)
                    num.set_color(INK)
                    nx = (ax + self.bar_len + 0.2) if self.num_column else (ax + w + 0.12)
                    num.move_to([nx + num.width / 2, ay, 0])
                    num.set_opacity(al if v > 0 else 0)
                return upd

            bar.add_updater(make_upd())
            # run the updater once so initial placement is right
            make_upd()(None)
            self.labels.append(lab)
            self.bars.append(bar)
            self.nums.append(num)
            self.trackers.append(tr)
            self.add(lab, bar, num)
        # centre labels + full-scale bars + number column horizontally, then settle the updaters
        left = min(l.get_left()[0] for l in self.labels)
        right = self.axis.get_center()[0] + self.bar_len + 0.85
        self.shift(RIGHT * (-(left + right) / 2))
        for b_ in self.bars:
            b_.update(0)

    # ---- animations
    def grow(self, i: int, run_time: float = 0.8):
        return AnimationGroup(
            self.labels[i].animate(run_time=min(run_time, 0.5)).set_opacity(1),
            self.trackers[i].animate(run_time=run_time).set_value(self.rows[i][1]),
        )

    def grow_all(self, run_time: float = 1.0, lag: float = 0.15):
        from manim import LaggedStart
        return LaggedStart(*[self.grow(i, run_time) for i in range(len(self.rows))], lag_ratio=lag)

    def set_value(self, i: int, v: float, run_time: float = 0.8):
        return self.trackers[i].animate(run_time=run_time).set_value(v)

    def dim(self, i: int, alpha: float = 0.35, run_time: float = 0.5):
        """Animation: fade row i (bar, number and label) to `alpha` of full opacity."""
        return AnimationGroup(self.alphas[i].animate(run_time=run_time).set_value(alpha),
                              self.labels[i].animate(run_time=run_time).set_opacity(alpha))

    def recolor(self, i: int, color):
        self.colors[i] = color

    def x_at(self, v: float) -> float:
        return float(self.axis.get_center()[0] + v / self.vmax * self.bar_len)

    def baseline(self, v: float, color=HILITE, label: str | None = None, label_size: float = SMALL):
        x = self.x_at(v)
        top = self.axis.get_top()[1] + 0.05
        bot = self.axis.get_bottom()[1] - 0.05
        ln = DashedLine([x, top, 0], [x, bot, 0], color=color, stroke_width=3, dash_length=0.12)
        g = VGroup(ln)
        if label:
            t = T(label, label_size, color).next_to(ln, UP, buff=0.08)
            g.add(t)
        return g

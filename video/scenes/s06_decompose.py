import re
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *
from scenes._shared import *

ROW_X = -2.8          # x of the sub-task rows while the context bar is on screen
BAR_X = 4.15


def upto(b, t, *anims):
    """Play `anims` so they end at beat time t (>= 0.2 s); with no anims just hold until t."""
    rt = t - b.elapsed()
    if anims:
        b.play(*anims, run_time=max(0.2, rt))
    else:
        b.wait(max(0.0, rt))


def arrow(a, b_, color=MUTED, width=3.0):
    return Arrow(a, b_, buff=0, color=color, stroke_width=width, max_tip_length_to_length_ratio=0.3,
                 tip_length=0.2)


class TaskRow(VGroup):
    """Numbered sub-task card. Starts as a dim PENDING outline; state(color) recolours outline + number."""

    def __init__(self, n, title, width=6.4):
        super().__init__()
        self.box = RoundedRectangle(corner_radius=0.12, width=width, height=0.72, stroke_color=FAINT,
                                    stroke_width=2.5, fill_color=PANEL, fill_opacity=1)
        self.num = T(str(n), 28, MUTED, weight=BOLD)
        self.name = T(title, 26, MUTED)
        self.num.move_to(self.box.get_left() + RIGHT * 0.38)
        self.name.next_to(self.num, RIGHT, buff=0.28)
        self.num.set_z_index(2)
        self.name.set_z_index(2)
        self.add(self.box, self.num, self.name)

    def state(self, color, text=INK):
        return AnimationGroup(self.box.animate.set_stroke(color), self.num.animate.set_color(color),
                              self.name.animate.set_color(text))


def end_fade(self, b, *extra):
    """Fade every mobject in the last stretch of the beat."""
    rt = max(0.4, min(0.6, b.remaining()))
    self.play(FadeOut(*self.mobjects), run_time=rt)


class S06_Decompose(NarratedScene):
    def construct(self):
        header = SectionHeader("Part 2 · Lines", "Decomposed, Least-to-Most")

        # ------------------------------------------------------------------ b01
        with self.beat("b01") as b:
            query = Chip("Plan a 3-day Tokyo itinerary", ROW, font_size=LABEL).move_to([-3.55, 0.6, 0])
            a1 = arrow([-1.0, 0.6, 0], [-0.1, 0.6, 0])
            pill = call_pill("call").move_to([0.7, 0.6, 0])
            a2 = arrow([1.4, 0.6, 0], [2.3, 0.6, 0])
            blob = VGroup(RoundedRectangle(corner_radius=0.3, width=2.4, height=1.7, stroke_color=MUTED,
                                           stroke_width=2.5, fill_color=PANEL, fill_opacity=1))
            for i, w in enumerate([1.7, 1.4, 1.7, 1.2, 1.5]):
                blob.add(Line([-w / 2, 0, 0], [w / 2, 0, 0], color=MUTED, stroke_width=3, stroke_opacity=0.7)
                         .move_to([0, 0.52 - i * 0.26, 0]).align_to(blob[0], LEFT).shift(RIGHT * 0.3))
            blob.move_to([3.6, 0.6, 0])
            plan_lbl = T("the plan", SMALL, MUTED).next_to(blob, DOWN, buff=0.15)
            self.play(FadeIn(header, shift=DOWN * 0.2), FadeIn(query, shift=RIGHT * 0.3), run_time=0.8)
            upto(b, 2.0, GrowArrow(a1), FadeIn(pill, shift=RIGHT * 0.2))
            upto(b, 2.9, Indicate(pill, color=HILITE), GrowArrow(a2))
            upto(b, 3.9, FadeIn(blob, shift=RIGHT * 0.3), FadeIn(plan_lbl))
            upto(b, b.mark("tasks"))
            rows = VGroup(*[TaskRow(i + 1, t) for i, t in enumerate(
                ["Define the Scope", "Identify Key Historical Sites", "Determine Traveler\u2019s Interests",
                 "Outline the Itinerary", "Estimate Duration"])])
            for i, r in enumerate(rows):
                r.move_to([0, 1.7 - 0.85 * i, 0])
            self.play(FadeOut(query, a1, pill, a2, shift=LEFT * 0.4),
                      FadeOut(blob, plan_lbl, scale=0.6, target_position=ORIGIN),
                      run_time=0.5)
            t0 = b.elapsed()
            for i, r in enumerate(rows):
                upto(b, t0 + 0.55 * (i + 1), FadeIn(r, shift=DOWN * 0.25))
            self.rows = rows

        # ------------------------------------------------------------------ b02
        with self.beat("b02") as b:
            rows = self.rows
            bar = Rectangle(width=2.0, height=4.6, stroke_color=DOC, stroke_width=3, fill_opacity=0)
            bar.move_to([BAR_X, -0.45, 0])
            fill_t = ValueTracker(0.0)

            def fill_upd(m):
                v = fill_t.get_value()
                h = max(1e-3, v * bar.height)
                new = Rectangle(width=bar.width, height=h, stroke_width=0, fill_color=DOC,
                                fill_opacity=0.6 if v > 0.002 else 0.0)
                new.move_to(bar.get_bottom() + UP * h / 2)
                m.become(new)
            fill = Rectangle(width=2.0, height=0.01, stroke_width=0, fill_opacity=0)
            fill.add_updater(fill_upd)
            divs = VGroup(*[Line(bar.get_left() + RIGHT * 0.04 + UP * (bar.height * (k / 5 - 0.5)),
                                 bar.get_right() + LEFT * 0.04 + UP * (bar.height * (k / 5 - 0.5)),
                                 color=BLACK, stroke_width=3) for k in range(1, 5)]).move_to(bar)
            ctx_lbl = T("context", 26, MUTED).next_to(bar, UP, buff=0.18)
            bar_g = VGroup(bar, fill, divs, ctx_lbl)
            pill = call_pill("call").move_to([1.7, 1.7, 0])
            self.play(rows.animate.shift(RIGHT * (ROW_X - 0.0)), FadeIn(bar_g, shift=LEFT * 0.4), run_time=0.9)
            upto(b, 1.2, rows[0].state(HILITE))
            upto(b, 1.5, FadeIn(pill, scale=0.8))
            upto(b, b.mark("ctx"), Indicate(pill, color=HILITE, scale_factor=1.2))
            # ctx: task 1 flows into the bar
            arr = arrow([0.55, 1.7, 0], [BAR_X - 1.05, 1.7, 0], color=MUTED)
            self.play(FadeOut(pill, scale=0.7), GrowArrow(arr), rows[0].state(PROJ),
                      fill_t.animate.set_value(0.1), run_time=0.6)
            upto(b, b.mark("ctx") + 1.5, Indicate(ctx_lbl, color=HILITE))
            upto(b, 4.5)
            tr_lbl = T("task + result", SMALL, MUTED).next_to(arr, UP, buff=0.12)
            upto(b, 4.9, FadeIn(tr_lbl, shift=UP * 0.1))
            # task and its result are appended (two dots ride the arrow, two slices land)
            d_task = Dot(arr.get_start(), radius=0.1, color=ROW)
            d_res = Dot(arr.get_start(), radius=0.1, color=PROJ)
            upto(b, 5.7)
            self.add(d_task)
            upto(b, 6.3, d_task.animate.move_to(arr.get_end()))
            self.remove(d_task)
            self.add(d_res)
            upto(b, 6.9, fill_t.animate.set_value(0.15), d_res.animate.move_to(arr.get_end()))
            self.remove(d_res)
            upto(b, 7.5, fill_t.animate.set_value(0.2))
            upto(b, b.mark("grow"), FadeOut(tr_lbl))
            for k in range(1, 5):
                t0 = b.elapsed()
                upto(b, t0 + 0.22, rows[k].state(HILITE))
                upto(b, t0 + 0.5, rows[k].state(PROJ), fill_t.animate.set_value(0.2 * (k + 1)))
            self.bar, self.fill_t, self.bar_g, self.arr, self.rows = bar, fill_t, bar_g, arr, rows

        # ------------------------------------------------------------------ b03
        with self.beat("b03") as b:
            rows, bar_g, bar, arr = self.rows, self.bar_g, self.bar, self.arr
            self.play(FadeOut(rows, arr, scale=0.4, target_position=bar.get_center()),
                      bar_g.animate.move_to([-2.0, -0.45, 0]), run_time=0.9)
            a_in = arrow([-0.9, -0.25, 0], [-0.1, -0.25, 0])
            syn = call_pill("synthesis").move_to([0.95, -0.25, 0])
            a_out = arrow([1.85, -0.25, 0], [2.8, -0.25, 0])
            fin = Chip("final answer", PROJ, filled=True, font_size=LABEL).move_to([4.25, -0.25, 0])
            upto(b, 1.5, GrowArrow(a_in), FadeIn(syn, shift=RIGHT * 0.2))
            upto(b, 2.2, Indicate(syn, color=HILITE), GrowArrow(a_out))
            upto(b, 2.9, FadeIn(fin, shift=RIGHT * 0.3))
            upto(b, 4.0)
            feed = VGroup(bar_g, a_in, syn, a_out, fin)
            bar_g[1].clear_updaters()
            self.play(FadeOut(feed, shift=UP * 1.4, scale=0.4), run_time=0.7)
            # least-to-most: rising staircase
            upto(b, b.mark("easy"))
            hs = [0.8, 1.6, 2.4, 3.2]
            xs = [-2.6, -0.9, 0.8, 2.5]
            steps, qs = VGroup(), VGroup()
            for k in range(4):
                col = interpolate_color(ManimColor(ROW), ManimColor(HILITE), k / 3)
                st = Rectangle(width=1.7, height=hs[k], stroke_color=col, stroke_width=3,
                               fill_color=col, fill_opacity=0.22)
                st.move_to([xs[k], -2.3 + hs[k] / 2, 0])
                q = T(f"Q{k + 1}", 26, INK).move_to(st.get_top() + DOWN * 0.38)
                steps.add(st)
                qs.add(q)
            hist_lbl = T("history", SMALL, MUTED).move_to([-5.2, 2.0, 0])
            hist = VGroup(*[Chip(f"Q{k + 1}  A{k + 1}", ROW, font_size=SMALL).move_to([-5.2, 1.3 - 0.7 * k, 0])
                            for k in range(4)])
            self.play(FadeIn(hist_lbl), run_time=0.4)
            t0 = b.elapsed()
            for k in range(4):
                upto(b, t0 + 0.7 * (k + 1) + 0.05,
                     FadeIn(steps[k], shift=UP * 0.3), FadeIn(qs[k]), FadeIn(hist[k], shift=RIGHT * 0.2))
            upto(b, b.at_word("asks") + 0.2)
            upto(b, b.at_word("easiest") - 0.1,
                 LaggedStart(*[Indicate(q, color=HILITE) for q in qs], lag_ratio=0.4))
            ax = arrow([-1.8, -2.78, 0], [1.9, -2.78, 0], color=MUTED)
            easy = T("easy", 26, ROW).move_to([-3.0, -2.78, 0])
            hard = T("hard", 26, HILITE).move_to([2.95, -2.78, 0])
            upto(b, b.at_word("easiest") + 0.5, FadeIn(easy), GrowArrow(ax))
            upto(b, b.at_word("hardest") + 0.4, FadeIn(hard))
            upto(b, b.mark("nosyn"))
            slot = DashedVMobject(RoundedRectangle(corner_radius=0.15, width=2.3, height=0.9,
                                                   stroke_color=FAINT, stroke_width=3), num_dashes=28)
            slot.move_to([5.0, 0.3, 0])
            slot_lbl = T("synthesis call", SMALL, MUTED).move_to(slot)
            slot_arr = DashedLine([3.4, 0.3, 0], [3.82, 0.3, 0], color=FAINT, stroke_width=3)
            slash = Line([3.95, -0.1, 0], [6.05, 0.7, 0], color=HOT, stroke_width=5)
            upto(b, b.mark("nosyn") + 0.8, FadeIn(slot, shift=LEFT * 0.2), FadeIn(slot_lbl), Create(slot_arr))
            upto(b, b.at_word("call", 2) + 0.3, Create(slash))
            upto(b, b.at_word("last", 2))
            last = Chip("last answer", PROJ, filled=True, font_size=LABEL).move_to([2.5, 1.5, 0])
            self.play(steps[3].animate.set_stroke(PROJ).set_fill(PROJ, 0.35), qs[3].animate.set_color(PROJ),
                      FadeIn(last, shift=DOWN * 0.2), run_time=0.7)
            self.stair = VGroup(steps, qs, hist_lbl, hist, ax, easy, hard, slot, slot_lbl, slot_arr, slash, last)

        # ------------------------------------------------------------------ b04
        with self.beat("b04") as b:
            lines = [
                "[DecomposedAgent]: Solving sub-task: 1.  **Define the Scope:** ...",
                "Result for '1.  **Define the Scope:** ...': Okay, I understand.",
                "...",
                "[DecomposedAgent]: Solving sub-task: 4.  **Outline the Itinerary:** ...",
                "Result for '4.  **Outline the Itinerary:** ...': Okay, I'm ready. ...",
                "[DecomposedAgent]: Solving sub-task: 5.  **Estimate Duration:** ...",
                "Result for '5.  **Estimate Duration:** ...': Okay, I understand. ...",
            ]
            term = Terminal(lines, title="benchmark_output.txt").move_to([0, 0.35, 0])
            term.line(2).set_color(MUTED)
            for i in range(len(lines)):
                term.line(i).set_opacity(0)
            self.play(FadeOut(self.stair), FadeIn(term), run_time=0.8)
            plan = [(0, 1.0), (1, 1.5), (2, 2.0), (3, 2.4), (4, 2.9), (5, 3.2), (6, 3.5)]
            for i, t in plan:
                upto(b, t, term.line(i).animate.set_opacity(1))
            upto(b, b.mark("ok"))
            okay = VGroup()
            for ln_i, s_ in enumerate(lines):
                hit = re.search(r"Okay, I(?:'m ready| understand)\.", s_)
                if hit:
                    okay.add(VGroup(*[c for c in term._cells[ln_i][hit.start():hit.end()] if c is not None]))
            self.play(*[g.animate.set_color(HOT) for g in okay], run_time=0.6)
            tag_ok = Chip("plan: fine", PROJ, font_size=LABEL).move_to([-2.4, -2.1, 0])
            tag_bad = Chip("solving: not", HOT, font_size=LABEL).move_to([2.4, -2.1, 0])
            upto(b, b.at_word("plan") + 0.2, FadeIn(tag_ok, shift=UP * 0.2))
            upto(b, b.at_word("solving") + 0.2, FadeIn(tag_bad, shift=UP * 0.2))
            upto(b, b.mark("motto") - 0.4)
            self.play(FadeOut(term, tag_ok, tag_bad), run_time=0.4)
            m = motto("Decomposition is only as good as the model\u2019s plan.")
            self.play(Write(m), run_time=0.9)
            b.wait(max(0.0, b.remaining() - 0.5))
            end_fade(self, b)

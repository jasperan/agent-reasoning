import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *
from scenes._shared import *


def at(b, t):
    """Hold until t seconds after the beat start (no-op if already past)."""
    d = t - b.elapsed()
    if d > 0.04:
        b.wait(d)


def atw(b, word, n=1, off=0.0):
    at(b, b.at_word(word, n) + off)


def box(label, color=DOC, w=2.8, h=1.0, size=30):
    r = RoundedRectangle(corner_radius=0.12, width=w, height=h, stroke_color=color, stroke_width=3,
                         fill_color=PANEL, fill_opacity=1)
    t = T(label, size, INK)
    t.move_to(r)
    t.set_z_index(r.z_index + 2)
    g = VGroup(r, t)
    g.rect, g.lab = r, t
    return g


def mono_panel(w, h, title=None, color=FAINT):
    r = RoundedRectangle(corner_radius=0.12, width=w, height=h, stroke_color=color, stroke_width=3,
                         fill_color=PANEL, fill_opacity=1)
    g = VGroup(r)
    g.rect = r
    if title:
        tt = T(title, SMALL, MUTED)
        tt.move_to(r.get_top() + DOWN * 0.3 + LEFT * (w / 2 - 0.3 - tt.width / 2))
        g.add(tt)
        g.title_mob = tt
    return g


def poly_arrow_s09(points, color, width=5):
    segs = [Line(points[i], points[i + 1], color=color, stroke_width=width) for i in range(len(points) - 2)]
    segs.append(Arrow(points[-2], points[-1], color=color, buff=0, stroke_width=width))
    return VGroup(*segs)


class Gauge(VGroup):
    """Horizontal 0..1 gauge with a threshold tick; needle, fill and number follow `tracker`."""

    def __init__(self, length=8.0, start=0.0, thr=0.9):
        super().__init__()
        self.tracker = ValueTracker(start)
        self.thr = thr
        self.bar = Line(LEFT * length / 2, RIGHT * length / 2, color=FAINT, stroke_width=16)
        self.fill = Line(LEFT * length / 2, LEFT * length / 2 + RIGHT * 0.02, stroke_width=16, color=HOT)
        self.tick = Line(UP * 0.4, DOWN * 0.4, color=INK, stroke_width=5)
        self.tick.move_to(self.bar.get_left() + RIGHT * length * thr)
        self.thr_label = T(f"threshold {thr}", 26, MUTED).next_to(self.tick, DOWN, buff=0.2)
        self.lo = T("0", 28, MUTED).next_to(self.bar, LEFT, buff=0.3)
        self.hi = T("1", 28, MUTED).next_to(self.bar, RIGHT, buff=0.3)
        self.needle = Triangle(color=HILITE, fill_opacity=1, stroke_width=0).scale(0.22).rotate(PI)
        self.num = DecimalNumber(start, num_decimal_places=2, font_size=44, color=HILITE)
        self.add(self.bar, self.fill, self.tick, self.thr_label, self.lo, self.hi, self.needle, self.num)

        def pos(v):
            a, z = self.bar.get_left(), self.bar.get_right()
            return a + (z - a) * v

        def u_fill(m):
            v = self.tracker.get_value()
            m.put_start_and_end_on(self.bar.get_left(), pos(max(v, 0.004)))
            m.set_color(PROJ if v >= self.thr - 1e-6 else HOT)

        def u_needle(m):
            m.move_to(pos(self.tracker.get_value()) + UP * 0.5)

        def u_num(m):
            v = self.tracker.get_value()
            m.set_value(v)
            m.set_color(PROJ if v >= self.thr - 1e-6 else HILITE)
            m.move_to(pos(v) + UP * 1.1)

        self.fill.add_updater(u_fill, call_updater=True)
        self.needle.add_updater(u_needle, call_updater=True)
        self.num.add_updater(u_num, call_updater=True)

    def to(self, v, run_time=1.0):
        return self.tracker.animate(run_time=run_time).set_value(v)


def pulse_dot_along(path_mob, run_time=0.7):
    d = Dot(radius=0.12, color=HILITE)
    d.move_to(path_mob.get_start())
    return d, MoveAlongPath(d, path_mob, run_time=run_time, rate_func=smooth)


def end_motto(scene, b, text):
    """Fade everything out before the motto mark, Write the motto on a clean frame, then fade it."""
    old = list(scene.mobjects)
    at(b, b.mark("motto") - 0.55)
    scene.play(FadeOut(*old), run_time=0.5)
    b.wait_until("motto")
    m = motto(text)
    scene.play(Write(m), run_time=0.8)
    b.wait(max(0.0, b.remaining() - 0.4))
    scene.play(FadeOut(m), run_time=0.4)


class S09_SelfCorrection(NarratedScene):
    def construct(self):
        hdr = SectionHeader("Part 2 · Loops", "Reflection, Refinement, Pipeline")

        # ------------------------------------------------------------------ b01: draft / critique / improve
        draft = box("Draft").move_to([-3.6, 1.5, 0])
        crit = box("Critique").move_to([0.9, 0.3, 0])
        impr = box("Improve").move_to([-3.6, -0.9, 0])
        a1 = Arrow(draft.rect.get_right(), crit.rect.get_top() + LEFT * 0.7, color=GRAPH, buff=0.08, stroke_width=5)
        a2 = Arrow(crit.rect.get_bottom() + LEFT * 0.7, impr.rect.get_right(), color=GRAPH, buff=0.08, stroke_width=5)
        a3 = Arrow(impr.rect.get_top() + RIGHT * 0.7, crit.rect.get_left(), color=GRAPH, buff=0.08, stroke_width=5)
        errors = T("errors", 28, HOT).next_to(a2, DOWN, buff=0.15).shift(RIGHT * 0.3)
        turn_dots = VGroup(*[Circle(radius=0.2, stroke_color=FAINT, stroke_width=3.5, fill_color=PROJ, fill_opacity=0)
                             for _ in range(5)]).arrange(RIGHT, buff=0.3)
        turn_lab = Mono("max_turns = 5", 26, MUTED)
        turns = VGroup(turn_dots, turn_lab).arrange(RIGHT, buff=0.5).move_to([-1.35, -2.55, 0])
        loop = VGroup(draft, crit, impr, a1, a2, a3, errors)

        with self.beat("b01") as b:
            self.play(FadeIn(hdr), FadeIn(draft, shift=UP * 0.2), run_time=0.6)
            at(b, 0.9)
            self.play(Indicate(draft.lab, color=HILITE), run_time=0.6)
            atw(b, "judge", off=-0.2)
            self.play(FadeIn(crit, shift=LEFT * 0.2), Create(a1), run_time=0.7)
            atw(b, "rewrite", off=-0.2)
            self.play(FadeIn(impr, shift=UP * 0.2), Create(a2), run_time=0.7)
            at(b, 3.8)
            dd, mvd = pulse_dot_along(a1, 0.8)
            self.add(dd)
            self.play(mvd, run_time=0.8)
            self.remove(dd)
            at(b, 4.9)
            self.play(Indicate(draft.lab, color=HILITE), run_time=0.6)
            at(b, 5.9)
            dd, mvd = pulse_dot_along(a1, 0.8)
            self.add(dd)
            self.play(mvd, run_time=0.8)
            self.remove(dd)
            at(b, 6.8)
            self.play(Indicate(crit.lab, color=HILITE), run_time=0.6)
            b.wait_until("loop")
            d, mv = pulse_dot_along(a2, 0.7)
            self.add(d)
            self.play(mv, a2.animate.set_color(HOT), FadeIn(errors, shift=UP * 0.1), run_time=0.7)
            self.play(Create(a3), run_time=0.4)
            d2, mv2 = pulse_dot_along(a3, 0.7)
            self.remove(d)
            self.add(d2)
            self.play(mv2, run_time=0.7)
            self.play(Indicate(crit.lab, color=HILITE), run_time=0.6)
            self.remove(d2)
            at(b, b.mark("five") - 1.9)
            self.play(FadeIn(turn_dots, lag_ratio=0.2), FadeIn(turn_lab), run_time=1.0)
            b.wait_until("five")
            for dot in turn_dots:
                self.play(dot.animate.set_fill(PROJ, opacity=1).set_stroke(PROJ), run_time=0.2)

        # ------------------------------------------------------------------ b02: exit condition
        tgt = loop.copy().scale(0.85).move_to([-3.1, 0.3, 0])
        t_crit, t_impr = tgt[1][0], tgt[2][0]
        panel = mono_panel(4.0, 2.1, "critique").move_to([3.7, 0.4, 0])
        panel.title_mob.scale(24 / 22)
        pcen = panel.rect.get_center()
        correct = Mono("CORRECT", 38, PROJ).move_to(pcen + DOWN * 0.2)
        pc = Arrow(t_crit.get_right(), panel.rect.get_left(), color=FAINT, buff=0.1, stroke_width=4)
        rule = Mono("len(critique) < 20", 24, MUTED).move_to([4.1, -1.1, 0])
        ex_s = t_crit.get_top() + RIGHT * 0.5
        final = Chip("final answer", PROJ, filled=True, font_size=LABEL).move_to(ex_s + UP * 1.4)
        exit_arrow = Arrow(ex_s, ex_s + UP * 1.0, color=PROJ, buff=0.0, stroke_width=5)
        blob = VGroup()
        for w, y in [(3.2, 0.3), (2.6, 0.05)]:
            blob.add(RoundedRectangle(corner_radius=0.04, width=w, height=0.12, stroke_width=0, fill_color=MUTED,
                                      fill_opacity=0.8).move_to(pcen + [-1.7 + w / 2, y - 0.1, 0]))
        for w, y in [(2.8, -0.35), (2.2, -0.62)]:
            blob.add(Dot(radius=0.07, color=HOT).move_to(pcen + [-1.7 + 0.1, y, 0]))
            blob.add(RoundedRectangle(corner_radius=0.04, width=w, height=0.12, stroke_width=0, fill_color=HOT,
                                      fill_opacity=0.9).move_to(pcen + [-1.45 + w / 2, y, 0]))
        ib = t_impr.get_bottom()
        elbow = poly_arrow_s09([[2.0, pcen[1] - 1.05, 0], [2.0, -2.3, 0], [ib[0], -2.3, 0], [ib[0], ib[1] - 0.02, 0]], HOT, 5)
        elbow.set_z_index(-1)

        with self.beat("b02") as b:
            self.play(loop.animate.scale(0.85).move_to([-3.1, 0.3, 0]), FadeOut(turns),
                      FadeIn(panel), FadeIn(pc), run_time=1.0)
            b.play(Write(correct), until="correct")
            self.play(Create(exit_arrow), FadeIn(final, shift=UP * 0.2), FadeIn(rule, shift=UP * 0.1), run_time=0.8)
            atw(b, "twenty", off=-0.1)
            self.play(Indicate(rule, color=HILITE), run_time=0.8)
            b.wait_until("ret")
            self.play(FadeOut(correct), FadeOut(exit_arrow), FadeOut(final), run_time=0.4)
            self.play(FadeIn(blob, shift=UP * 0.1), run_time=0.5)
            self.play(Create(elbow), run_time=1.0)
            d, mv = pulse_dot_along(elbow[1], 0.8)
            d.move_to(elbow[0].get_start())
            self.add(d)
            self.play(mv, run_time=0.8)
            self.remove(d)

        # ------------------------------------------------------------------ b03: SCORE / FEEDBACK + parser
        sp = mono_panel(5.8, 2.3, "critic reply").move_to([-1.5, 1.35, 0])
        sp.title_mob.scale(24 / 22)
        l1 = Mono("SCORE: 0.7", 34, INK)
        l2 = Mono("FEEDBACK: ...", 34, INK)
        l1.move_to(sp.rect.get_center() + DOWN * 0.1).align_to(sp.rect, LEFT).shift(RIGHT * 0.5)
        l2.next_to(l1, DOWN, buff=0.22, aligned_edge=LEFT)
        num07 = l1[-3:]
        pill = call_pill("critic", font_size=26).next_to(sp.rect, UP, buff=0.12).align_to(sp.rect, RIGHT)
        gauge = Gauge(8.0, 0.0).move_to([0, -1.1, 0])
        note_a = T("no score found", 28, MUTED)
        note_b = Arrow(LEFT * 0.5, RIGHT * 0.5, color=MUTED, buff=0, stroke_width=4)
        note_c = T("0.5", 28, MUTED)
        note = VGroup(note_a, note_b, note_c).arrange(RIGHT, buff=0.25).move_to([0, -2.75, 0])
        parser = Chip("parser", GRAPH, font_size=26).move_to([3.5, 1.35, 0])

        with self.beat("b03") as b:
            self.play(FadeOut(*loop), FadeOut(panel), FadeOut(pc), FadeOut(blob), FadeOut(elbow), FadeOut(rule),
                      run_time=0.5)
            self.play(FadeIn(sp), run_time=0.5)
            at(b, 1.2)
            self.play(FadeIn(pill, shift=DOWN * 0.1), run_time=0.4)
            at(b, 2.6)
            self.play(Indicate(sp.title_mob, color=HILITE), run_time=0.6)
            at(b, 3.9)
            self.play(Write(l1), run_time=0.8)
            at(b, 5.0)
            self.play(Indicate(num07, color=HILITE), run_time=0.7)
            at(b, 6.5)
            self.play(Write(l2), run_time=0.8)
            at(b, 7.3)
            self.play(FadeIn(parser, shift=DOWN * 0.1), run_time=0.5)
            b.wait_until("parse")
            hl = SurroundingRectangle(num07, color=HILITE, buff=0.06, stroke_width=3)
            self.play(Create(hl), run_time=0.3)
            cp = num07.copy().set_color(HILITE)
            self.add(cp)
            self.play(FadeIn(gauge), cp.animate.move_to(gauge.bar.get_left() + RIGHT * 0.7 * 8.0 + UP * 1.1),
                      run_time=0.8)
            self.play(gauge.to(0.7, 0.6), FadeOut(cp), FadeOut(hl), run_time=0.6)
            atw(b, "cannot", off=-0.1)
            self.play(FadeIn(note, shift=UP * 0.1), run_time=0.6)

        # ------------------------------------------------------------------ b04: refine loop and pipeline
        it = CallMeter("iteration", color=HILITE).move_to([0, 2.55, 0])
        rounds = T("up to 10 rounds", 28, MUTED).move_to([0, -1.5, 0])
        acc = Chip("ACCEPTED", PROJ, filled=True, font_size=BODY).move_to([0, -2.5, 0])
        names = ["Technical\nAccuracy", "Structure &\nClarity", "Technical\nDepth", "Examples &\nAnalogies",
                 "Professional\nPolish"]
        xs = [-5.14, -2.57, 0.0, 2.57, 5.14]
        SY = 0.9
        stage = []
        for i, nm in enumerate(names):
            r = RoundedRectangle(corner_radius=0.12, width=2.35, height=1.3, stroke_color=GRAPH, stroke_width=3,
                                 fill_color=PANEL, fill_opacity=1).move_to([xs[i], SY, 0])
            lab = T(nm, 24, INK, line_spacing=0.8).move_to(r)
            lab.set_z_index(r.z_index + 2)
            bd = Circle(radius=0.23, stroke_color=GRAPH, stroke_width=2.5, fill_color=BG, fill_opacity=1)
            bd.move_to(r.get_corner(UL))
            bn = T(str(i + 1), 24, GRAPH).move_to(bd)
            bd.set_z_index(r.z_index + 2)
            bn.set_z_index(r.z_index + 3)
            g = VGroup(r, bd, bn)
            g.rect, g.lab = r, lab
            stage.append(g)
        labs = [s.lab for s in stage]

        with self.beat("b04") as b:
            self.play(FadeOut(sp), FadeOut(l1), FadeOut(l2), FadeOut(pill), FadeOut(parser), FadeOut(note),
                      gauge.animate.move_to([0, 0.2, 0]), FadeIn(it, shift=DOWN * 0.1), run_time=0.8)
            self.play(gauge.to(0.55, 0.9), it.set_to(1, 0.9), run_time=0.9)
            at(b, 2.3)
            self.play(gauge.to(0.78, 0.9), it.set_to(2, 0.9), run_time=0.9)
            at(b, 3.4)
            self.play(Indicate(gauge.thr_label, color=HILITE), run_time=0.6)
            at(b, 4.0)
            self.play(FadeIn(rounds, shift=UP * 0.1), run_time=0.5)
            at(b, b.mark("accept") - 0.8)
            self.play(gauge.to(0.92, 0.8), it.set_to(3, 0.8), run_time=0.8)
            b.wait_until("accept")
            self.play(FadeIn(acc, scale=0.7), FadeOut(rounds), run_time=0.5)
            self.play(Indicate(acc.label, color=HILITE), run_time=0.6)
            at(b, b.mark("stages") - 0.6)
            gauge.suspend_updating()
            self.play(gauge.animate.scale(0.15).move_to(stage[0].rect.get_center()).set_opacity(0.0),
                      FadeOut(it), FadeOut(acc), run_time=0.55)
            self.remove(gauge)
            b.wait_until("stages")
            self.play(LaggedStart(*[FadeIn(s, scale=0.9) for s in stage], lag_ratio=0.2), run_time=1.2)
            for lab, (w, n) in zip(labs, [("technical", 1), ("structure", 1), ("technical", 2), ("examples", 1),
                                           ("professional", 1)]):
                atw(b, w, n, off=-0.1)
                self.play(FadeIn(lab, shift=UP * 0.12), run_time=0.45)

        # ------------------------------------------------------------------ b05: stage loops, guard, calls
        loops, badges = VGroup(), VGroup()
        for x in xs:
            arc = Arc(radius=0.26, start_angle=PI * 0.9, angle=-PI * 1.6, color=GRAPH, stroke_width=4)
            arc.add_tip(tip_length=0.15)
            arc.move_to([x - 0.35, 2.2, 0])
            loops.add(arc)
            badges.add(Chip("3x", GRAPH, font_size=24).move_to([x + 0.4, 2.2, 0]))
        marker = RoundedRectangle(corner_radius=0.05, width=0.36, height=0.48, stroke_width=0, fill_color=HILITE,
                                  fill_opacity=1).move_to([xs[0], -0.3, 0])
        marker_lab = T("draft", 24, HILITE).next_to(marker, DOWN, buff=0.12)
        mk = VGroup(marker, marker_lab)
        gx = (xs[2] + xs[3]) / 2
        guard = Chip("GUARD", HOT, font_size=BODY).move_to([gx, -1.7, 0])
        reply = Mono("I'm ready ...", 24, HOT)
        reply_box = RoundedRectangle(corner_radius=0.1, width=reply.width + 0.4, height=0.55, stroke_color=HOT,
                                     stroke_width=2.5, fill_color=PANEL, fill_opacity=1)
        reply.move_to(reply_box)
        rep = VGroup(reply_box, reply).move_to([5.0, -1.7, 0])
        kept = T("previous draft kept", 26, MUTED).move_to([-2.4, -1.2, 0])
        meter = CallMeter("LLM calls", cap=31, font_size=LABEL)
        cap = VGroup(Tx(r"1 + 5 \times 3 \times 2", size=40, color=INK), T("at most", 28, MUTED)).arrange(RIGHT, buff=0.25)
        bottom = VGroup(meter, cap).arrange(RIGHT, buff=0.9).move_to([0, -2.85, 0])

        with self.beat("b05") as b:
            self.play(LaggedStart(*[FadeIn(m, scale=0.8) for m in loops], lag_ratio=0.15), run_time=0.9)
            self.play(LaggedStart(*[FadeIn(m, shift=LEFT * 0.1) for m in badges], lag_ratio=0.15), run_time=0.7)
            self.play(FadeIn(mk), run_time=0.3)
            at(b, 1.9)
            self.play(mk.animate.move_to([xs[1], -0.5, 0]), run_time=0.7)
            self.play(mk.animate.move_to([xs[2], -0.5, 0]), run_time=0.7)
            b.wait_until("guard")
            self.play(FadeIn(guard, shift=DOWN * 0.1), FadeIn(rep, shift=LEFT * 0.2), run_time=0.4)
            self.play(rep.animate.move_to([gx + 2.2, -1.7, 0]), run_time=0.6)
            self.play(Flash(guard.box.get_right(), color=HOT, line_length=0.2, flash_radius=0.3),
                      rep.animate.shift(RIGHT * 0.35).set_opacity(0.0), run_time=0.5)
            self.remove(rep)
            atw(b, "previous", off=-0.1)
            self.play(FadeIn(kept, shift=UP * 0.1), Indicate(marker, color=HILITE), run_time=0.7)
            b.wait_until("calls")
            self.play(FadeIn(meter), run_time=0.2)
            self.play(meter.set_to(31, 0.9), FadeIn(cap, shift=UP * 0.1), run_time=0.9)
            end_motto(self, b, "Judge, rewrite, repeat.")

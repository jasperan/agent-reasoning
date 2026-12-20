import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *
from scenes._shared import *


def at(b, t):
    d = t - b.elapsed()
    if d > 0.04:
        b.wait(d)


def atw(b, word, n=1, off=0.0):
    at(b, b.at_word(word, n) + off)


def node(label, color, w, h=0.8, size=26):
    r = RoundedRectangle(corner_radius=0.14, width=w, height=h, stroke_color=color, stroke_width=3.5,
                         fill_color=PANEL, fill_opacity=1)
    t = T(label, size, INK)
    t.move_to(r)
    t.set_z_index(r.z_index + 2)
    g = VGroup(r, t)
    g.rect, g.lab = r, t
    return g


def full_card(label, color, x, y, w=3.5, h=1.3):
    rect = RoundedRectangle(corner_radius=0.14, width=w, height=h, stroke_color=color, stroke_width=3.5,
                            fill_color=PANEL, fill_opacity=1)
    lab = T(label, LABEL, color, weight=BOLD)
    lab.move_to(rect.get_corner(UL) + RIGHT * (0.25 + lab.width / 2) + DOWN * 0.32)
    bars = VGroup(*[RoundedRectangle(corner_radius=0.05, width=ww, height=0.13, stroke_width=0, fill_color=color,
                                     fill_opacity=0.7) for ww in (w * 0.8, w * 0.55)])
    bars.arrange(DOWN, buff=0.22, aligned_edge=LEFT)
    bars.move_to(rect.get_center() + DOWN * 0.2).align_to(rect, LEFT).shift(RIGHT * 0.3)
    pill = call_pill("call", font_size=24).move_to(rect.get_corner(UR) + LEFT * 0.8)
    lab.set_z_index(rect.z_index + 2)
    bars.set_z_index(rect.z_index + 2)
    pill.set_z_index(rect.z_index + 3)
    g = VGroup(rect, lab, bars, pill)
    g.rect, g.lab, g.pill = rect, lab, pill
    g.move_to([x, y, 0])
    return g


XS = [-4.0, 0.0, 4.0]
COLS = [ROW, DOC, PROJ]


def compact_row(y, letters=True, scale_h=0.55):
    g = VGroup()
    for x, c, l in zip(XS, COLS, ("Q", "A", "N")):
        r = RoundedRectangle(corner_radius=0.1, width=3.5, height=scale_h, stroke_color=c, stroke_width=3,
                             fill_color=PANEL, fill_opacity=1).move_to([x, y, 0])
        g.add(r)
        if letters:
            t = T(l, 26, c, weight=BOLD).move_to(r.get_left() + RIGHT * 0.3)
            t.set_z_index(r.z_index + 2)
            g.add(t)
    return g


def poly_arrow(points, color, width=5):
    segs = [Line(points[i], points[i + 1], color=color, stroke_width=width) for i in range(len(points) - 2)]
    segs.append(Arrow(points[-2], points[-1], color=color, buff=0, stroke_width=width))
    return VGroup(*segs)


def end_motto(scene, b, text):
    old = list(scene.mobjects)
    at(b, b.mark("motto") - 0.55)
    scene.play(FadeOut(*old), run_time=0.5)
    b.wait_until("motto")
    m = motto(text)
    scene.play(Write(m), run_time=0.8)
    b.wait(max(0.0, b.remaining() - 0.4))
    scene.play(FadeOut(m), run_time=0.4)


class S11_QuestionsAndAnalogies(NarratedScene):
    def construct(self):
        hdr = SectionHeader("Part 2 · Conversations", "Socratic, Analogical")

        # ------------------------------------------------------------------ b01: one clarifying question
        query = Chip("query", ROW, font_size=BODY).move_to([0, 2.6, 0])
        q = full_card("Q1", ROW, 0, 0.5)
        q.scale(1.55).move_to([0, 0.5, 0])
        q_in = Arrow(query.get_bottom(), q.rect.get_top(), color=GRAPH, buff=0.1, stroke_width=4)
        tags = VGroup(*[Chip(t_, GRAPH, font_size=LABEL) for t_ in ("assumption", "definition", "sub-problem")])
        tags.arrange(RIGHT, buff=0.4).move_to([0, -1.7, 0])

        with self.beat("b01") as b:
            self.play(FadeIn(hdr), FadeIn(query, shift=DOWN * 0.2), run_time=0.6)
            atw(b, "asking", off=-0.1)
            self.play(Create(q_in), FadeIn(q.rect), FadeIn(q.lab), FadeIn(q[2]), run_time=0.8)
            atw(b, "generates", off=-0.1)
            self.play(FadeIn(q.pill, scale=0.8), run_time=0.5)
            atw(b, "clarifying", off=-0.1)
            self.play(Indicate(q.lab, color=HILITE), run_time=0.7)
            b.wait_until("probe")
            self.play(LaggedStart(*[FadeIn(t_, shift=DOWN * 0.5) for t_ in tags], lag_ratio=0.35), run_time=1.3)
            atw(b, "sub-problem", off=0.0)
            self.play(Indicate(tags[2].label, color=HILITE), run_time=0.7)

        # ------------------------------------------------------------------ b02: Q -> A -> narrows to
        ROWY = [2.0, 1.2, 0.4, -0.4, -1.2]
        a_card = full_card("A", DOC, XS[1], 0.5)
        n_card = full_card("narrows to", PROJ, XS[2], 0.5)
        qa = Arrow([-2.2, 0.5, 0], [-1.8, 0.5, 0], color=GRAPH, buff=0, stroke_width=4, max_tip_length_to_length_ratio=0.6)
        an = Arrow([1.8, 0.5, 0], [2.2, 0.5, 0], color=GRAPH, buff=0, stroke_width=4, max_tip_length_to_length_ratio=0.6)
        meter = CallMeter("LLM calls", start=1, font_size=LABEL).move_to([3.9, 3.0, 0])
        rows = [compact_row(y) for y in ROWY]
        next_q = RoundedRectangle(corner_radius=0.1, width=3.5, height=0.55, stroke_color=ROW, stroke_width=3,
                                  fill_color=PANEL, fill_opacity=1).move_to([XS[0], -2.05, 0])
        nq_lab = T("next Q", 26, ROW).move_to(next_q)
        nq_lab.set_z_index(3)
        elbow = poly_arrow([[5.75, ROWY[4], 0], [6.2, ROWY[4], 0], [6.2, -2.75, 0], [XS[0], -2.75, 0], [XS[0], -2.35, 0]],
                           GRAPH, 4)
        elbow.set_z_index(-1)
        ctx = T("context", 26, GRAPH).move_to([1.5, -3.1, 0])
        synth = call_pill("synthesis", font_size=26).move_to([XS[2], -2.05, 0])

        with self.beat("b02") as b:
            self.play(FadeOut(tags), FadeOut(q_in), FadeOut(query), FadeIn(meter, shift=DOWN * 0.1),
                      q.animate.scale(1 / 1.55).move_to([XS[0], 0.5, 0]), run_time=0.8)
            at(b, 0.9)
            self.play(Create(qa), FadeIn(a_card.rect), FadeIn(a_card.lab), FadeIn(a_card[2]), run_time=0.7)
            self.play(FadeIn(a_card.pill, scale=0.8), meter.set_to(2, 0.5), run_time=0.5)
            at(b, 2.0)
            self.play(Create(an), FadeIn(n_card.rect), FadeIn(n_card.lab), FadeIn(n_card[2]), run_time=0.7)
            self.play(FadeIn(n_card.pill, scale=0.8), meter.set_to(3, 0.5), run_time=0.5)
            at(b, 3.5)
            self.play(Indicate(n_card[2], color=HILITE), run_time=0.7)
            at(b, 4.5)
            self.play(Indicate(q.lab, color=HILITE), run_time=0.6)
            at(b, 5.2)
            self.play(Indicate(n_card.lab, color=HILITE), run_time=0.7)
            b.wait_until("chain")
            full_row = VGroup(q, a_card, n_card, qa, an)
            self.play(full_row.animate.shift(UP * 0.9), run_time=0.5)
            self.play(full_row.animate.scale(0.55).move_to([0, ROWY[0], 0]).set_opacity(0.0),
                      FadeIn(rows[0]), run_time=0.6)
            self.remove(full_row)
            self.play(LaggedStart(*[FadeIn(r, shift=DOWN * 0.1) for r in rows[1:]], lag_ratio=0.3),
                      meter.set_to(15, 1.8), run_time=1.8)
            atw(b, "context", off=-0.1)
            self.play(Create(elbow), FadeIn(next_q), FadeIn(nq_lab), FadeIn(ctx, shift=UP * 0.1), run_time=1.0)
            atw(b, "synthesis", off=-0.1)
            self.play(FadeIn(synth, scale=0.8), meter.set_to(16, 0.5), run_time=0.6)

        # ------------------------------------------------------------------ b03: four-step analogical flow
        step_names = ["1  identify", "2  generate", "3  transfer", "4  synthesize"]
        steps = VGroup(*[Chip(s_, GRAPH, font_size=LABEL) for s_ in step_names])
        steps.arrange(DOWN, buff=0.75, aligned_edge=LEFT).move_to([-4.6, 0.0, 0])
        steps.shift(RIGHT * (-6.4 - steps.get_left()[0]))
        target = node("target problem", ROW, 2.9).move_to([1.0, 2.2, 0])
        struct = node("abstract structure", GRAPH, 3.3).move_to([1.0, 0.5, 0])
        dom = [node(f"domain {c}", DOC, 1.9).move_to([5.0, y, 0]) for c, y in zip("ABC", (1.4, 0.3, -0.8))]
        e_ts = Arrow(target.rect.get_bottom(), struct.rect.get_top(), color=GRAPH, buff=0.05, stroke_width=4)
        e_sd = [Arrow(struct.rect.get_right(), d.rect.get_left(), color=GRAPH, buff=0.06, stroke_width=4) for d in dom]
        nosolve = T("without solving it", 24, MUTED).move_to([1.0, -0.2, 0])
        sol_path = poly_arrow([dom[1].rect.get_right(), [6.3, 0.3, 0], [6.3, 2.2, 0], target.rect.get_right()], HILITE, 5)
        sol_lab = T("solution", 26, HILITE).move_to([4.4, 2.6, 0])
        ans = Chip("answer", PROJ, filled=True, font_size=BODY).move_to([1.0, -1.7, 0])
        ans_path = poly_arrow([target.rect.get_left(), [-1.15, 2.2, 0], [-1.15, -1.7, 0], ans.get_left()], PROJ, 4)
        graph = VGroup(target, struct, *dom, e_ts, *e_sd, sol_path, sol_lab, ans, ans_path)
        allg = VGroup(graph, nosolve)
        allg.scale(1.18).move_to([0, 0, 0])
        allg.shift(RIGHT * (-2.7 - allg.get_left()[0]))
        allg.shift(UP * (-0.1 - allg.get_center()[1]))

        with self.beat("b03") as b:
            self.play(FadeOut(*[m for m in self.mobjects if m is not hdr]), run_time=0.6)
            self.play(LaggedStart(*[FadeIn(s_, shift=RIGHT * 0.2) for s_ in steps], lag_ratio=0.25),
                      FadeIn(target, shift=DOWN * 0.2), run_time=1.4)
            b.wait_until("structure")
            self.play(Create(e_ts), FadeIn(struct, shift=UP * 0.2), Indicate(steps[0].label, color=HILITE), run_time=0.8)
            atw(b, "without", off=-0.1)
            self.play(FadeIn(nosolve, shift=UP * 0.1), run_time=0.6)
            b.wait_until("gen")
            self.play(FadeOut(nosolve), Indicate(steps[1].label, color=HILITE),
                      LaggedStart(*[AnimationGroup(Create(e), FadeIn(d, shift=RIGHT * 0.2)) for e, d in zip(e_sd, dom)],
                                  lag_ratio=0.3), run_time=1.4)
            atw(b, "different", off=-0.1)
            self.play(LaggedStart(*[Indicate(d.lab, color=HILITE) for d in dom], lag_ratio=0.3), run_time=1.3)
            b.wait_until("pick")
            self.play(Indicate(steps[2].label, color=HILITE),
                      dom[1].rect.animate.set_stroke(HILITE, width=5),
                      dom[0].animate.set_opacity(0.35), dom[2].animate.set_opacity(0.35), run_time=0.6)
            self.play(Create(sol_path), FadeIn(sol_lab, shift=UP * 0.1), run_time=1.2)
            b.wait_until("synth")
            self.play(Indicate(steps[3].label, color=HILITE), Create(ans_path), FadeIn(ans, shift=LEFT * 0.2),
                      run_time=1.0)

        # ------------------------------------------------------------------ b04: both side by side
        # left icon: borrow loop (target -> structure -> domain -> back); right icon: narrowing funnel
        lc = np.array([-3.4, 0.5, 0])
        n_t = Circle(radius=0.38, stroke_color=ROW, stroke_width=4, fill_color=ROW, fill_opacity=0.25).move_to(lc + UP * 1.2)
        n_s = Circle(radius=0.38, stroke_color=GRAPH, stroke_width=4, fill_color=GRAPH, fill_opacity=0.25).move_to(lc + [-1.3, -0.6, 0])
        n_d = Circle(radius=0.38, stroke_color=DOC, stroke_width=4, fill_color=DOC, fill_opacity=0.25).move_to(lc + [1.3, -0.6, 0])
        i1 = Arrow(n_t.get_center(), n_s.get_center(), color=GRAPH, buff=0.42, stroke_width=4)
        i2 = Arrow(n_s.get_center(), n_d.get_center(), color=GRAPH, buff=0.42, stroke_width=4)
        i3 = Arrow(n_d.get_center(), n_t.get_center(), color=HILITE, buff=0.42, stroke_width=5)
        borrow_icon = VGroup(n_t, n_s, n_d, i1, i2, i3)
        fc = np.array([3.4, 0.5, 0])
        funnel = VGroup(*[RoundedRectangle(corner_radius=0.08, width=w, height=0.38, stroke_color=PROJ, stroke_width=3,
                                           fill_color=PROJ, fill_opacity=0.25) for w in (4.0, 3.2, 2.4, 1.6, 0.8)])
        funnel.arrange(DOWN, buff=0.15).move_to(fc + UP * 0.2)
        narrows = T("narrows", HEADING, PROJ).move_to([3.4, -1.75, 0])
        borrows = T("borrows", HEADING, DOC).move_to([-3.4, -1.75, 0])

        with self.beat("b04") as b:
            self.play(FadeOut(*[m for m in self.mobjects if m is not hdr]), run_time=0.5)
            self.play(LaggedStart(FadeIn(borrow_icon, shift=RIGHT * 0.3), FadeIn(funnel, shift=LEFT * 0.3),
                                  lag_ratio=0.5), run_time=1.4)
            at(b, 2.0)
            lp = Dot(radius=0.12, color=HILITE).move_to(n_t.get_center())
            self.add(lp)
            self.play(MoveAlongPath(lp, Polygon(n_t.get_center(), n_s.get_center(), n_d.get_center(),
                                                n_t.get_center()), rate_func=linear), run_time=0.9)
            self.remove(lp)
            atw(b, "narrows", off=-0.1)
            self.play(Write(narrows), LaggedStart(*[Indicate(f, color=PROJ) for f in funnel], lag_ratio=0.2),
                      run_time=1.2)
            atw(b, "borrows", off=-0.1)
            self.play(Write(borrows), Indicate(n_d, color=HILITE), run_time=0.9)
            end_motto(self, b, "Ask, or borrow.")

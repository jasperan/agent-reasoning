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


def bubble(title, color, w=4.6, h=2.5, tail_dir=1):
    """Speech bubble: outlined rounded rect with a tail pointing down toward the judge."""
    r = RoundedRectangle(corner_radius=0.25, width=w, height=h, stroke_color=color, stroke_width=3.5,
                         fill_color=PANEL, fill_opacity=1)
    tail = Polygon([0, 0, 0], [0.5, 0.0, 0], [0.0, -0.6, 0], stroke_color=color, stroke_width=3.5,
                   fill_color=PANEL, fill_opacity=1)
    if tail_dir < 0:
        tail.flip(RIGHT).shift(RIGHT * 0.0)
    tail.move_to(r.get_bottom() + RIGHT * 0.9 * tail_dir + DOWN * 0.2)
    tail.set_z_index(r.z_index - 1)
    cover = Line(tail.get_corner(UL) + RIGHT * 0.03, tail.get_corner(UR) + LEFT * 0.03, color=PANEL, stroke_width=5)
    cover.move_to(r.get_bottom() + RIGHT * 0.9 * tail_dir + UP * 0.0)
    cover.set_z_index(r.z_index + 1)
    ttl = T(title, BODY, color, weight=BOLD)
    ttl.move_to(r.get_corner(UL) + RIGHT * (0.3 + ttl.width / 2) + DOWN * 0.38)
    ttl.set_z_index(r.z_index + 2)
    g = VGroup(tail, r, cover, ttl)
    g.rect, g.ttl, g.tail = r, ttl, tail
    return g


def text_lines(color, n=3, w=3.7, bubble_rect=None):
    ws = [w, w * 0.85, w * 0.6][:n]
    g = VGroup(*[RoundedRectangle(corner_radius=0.05, width=x, height=0.16, stroke_width=0, fill_color=color,
                                  fill_opacity=0.85) for x in ws])
    g.arrange(DOWN, buff=0.3, aligned_edge=LEFT)
    if bubble_rect is not None:
        g.move_to(bubble_rect.get_center() + DOWN * 0.3)
        g.align_to(bubble_rect, LEFT).shift(RIGHT * 0.4)
    return g


def arrow_chip(a, b_, color=GRAPH):
    ta, tb = T(a, 24, INK), T(b_, 24, INK)
    ar = Arrow(LEFT * 0.35, RIGHT * 0.35, color=color, buff=0, stroke_width=3.5, max_tip_length_to_length_ratio=0.5)
    row = VGroup(ta, ar, tb).arrange(RIGHT, buff=0.2)
    r = RoundedRectangle(corner_radius=0.3, width=row.width + 0.5, height=0.62, stroke_color=color, stroke_width=2.5,
                         fill_color=color, fill_opacity=0.1).move_to(row)
    g = VGroup(r, row)
    g.rect = r
    return g


def trio_row():
    """PRO, CON, JUDGE chips in a row (about 5.4 wide), centred at ORIGIN."""
    pro = Chip("PRO", ROW, font_size=BODY)
    con = Chip("CON", DOC, font_size=BODY)
    jdg = Chip("JUDGE", GRAPH, font_size=BODY)
    g = VGroup(pro, con, jdg).arrange(RIGHT, buff=0.35)
    g.pro, g.con, g.jdg = pro, con, jdg
    return g


def end_motto(scene, b, text):
    old = list(scene.mobjects)
    at(b, b.mark("motto") - 0.55)
    scene.play(FadeOut(*old), run_time=0.5)
    b.wait_until("motto")
    m = motto(text)
    scene.play(Write(m), run_time=0.8)
    b.wait(max(0.0, b.remaining() - 0.4))
    scene.play(FadeOut(m), run_time=0.4)


class S10_Debate(NarratedScene):
    def construct(self):
        hdr = SectionHeader("Part 2 · Conversations", "Adversarial Debate")

        # ------------------------------------------------------------------ b01: three voices
        query = Chip("question", ROW, font_size=BODY).move_to([0, 2.6, 0])
        pro_b = bubble("PRO", ROW, tail_dir=1).move_to([-3.95, 0.7, 0])
        con_b = bubble("CON", DOC, tail_dir=-1).move_to([3.95, 0.7, 0])
        judge = VGroup(RoundedRectangle(corner_radius=0.15, width=3.4, height=1.1, stroke_color=GRAPH,
                                        stroke_width=3.5, fill_color=PANEL, fill_opacity=1),
                       T("JUDGE", HEADING - 6, GRAPH, weight=BOLD))
        judge.rect = judge[0]
        judge.move_to([0, -2.1, 0])
        pro_l = text_lines(ROW, bubble_rect=pro_b.rect)
        con_l = text_lines(DOC, bubble_rect=con_b.rect)
        pro_pill = call_pill("call", font_size=26).next_to(pro_b.rect.get_corner(UR), DL, buff=0.1).shift(LEFT * 0.1 + DOWN * 0.1)
        con_pill = call_pill("call", font_size=26).next_to(con_b.rect.get_corner(UR), DL, buff=0.1).shift(LEFT * 0.1 + DOWN * 0.1)
        sees = Arrow(pro_b.rect.get_right() + RIGHT * 0.1, con_b.rect.get_left() + LEFT * 0.1, color=GRAPH, buff=0.0,
                     stroke_width=4)
        sees_lab = T("sees the argument", 24, MUTED).next_to(sees, UP, buff=0.12)

        with self.beat("b01") as b:
            self.play(FadeIn(hdr), FadeIn(query, shift=DOWN * 0.2), run_time=0.6)
            atw(b, "three", off=-0.1)
            self.play(FadeIn(judge, shift=UP * 0.2), run_time=0.6)
            atw(b, "round", off=-0.1)
            self.play(FadeIn(pro_b, shift=RIGHT * 0.2), FadeIn(con_b, shift=LEFT * 0.2), run_time=0.7)
            b.wait_until("pro")
            self.play(FadeIn(pro_pill, scale=0.8), LaggedStart(*[Create(x) if False else FadeIn(x, shift=RIGHT * 0.15) for x in pro_l],
                                                              lag_ratio=0.3), run_time=0.9)
            b.wait_until("con")
            self.play(Create(sees), FadeIn(sees_lab, shift=UP * 0.1), run_time=0.7)
            self.play(FadeIn(con_pill, scale=0.8), LaggedStart(*[FadeIn(x, shift=RIGHT * 0.15) for x in con_l],
                                                              lag_ratio=0.3), run_time=0.9)

        # ------------------------------------------------------------------ b02: judge format
        card_panel = RoundedRectangle(corner_radius=0.15, width=9.4, height=3.5, stroke_color=GRAPH, stroke_width=3.5,
                                      fill_color=PANEL, fill_opacity=1).move_to([0, 0.75, 0])
        card_title = T("JUDGE", LABEL, GRAPH, weight=BOLD).move_to(card_panel.get_corner(UL) + RIGHT * 0.9 + DOWN * 0.38)
        keys = ["PRO_SCORE:", "CON_SCORE:", "WINNER:", "COMMENTARY:"]
        vals = ["<number>", "<number>", "<PRO or CON>", "<brief explanation>"]
        kcols = [ROW, DOC, PROJ, MUTED]
        lines = []
        for k, v, c in zip(keys, vals, kcols):
            ln = Mono(f"{k} {v}", 30, INK)
            ln[:len(k)].set_color(c)
            lines.append(ln)
        block = VGroup(*lines).arrange(DOWN, buff=0.2, aligned_edge=LEFT)
        block.move_to(card_panel.get_center() + DOWN * 0.25).align_to(card_panel, LEFT).shift(RIGHT * 0.5)
        range_lab = T("0 to 10", 28, MUTED).move_to([card_panel.get_right()[0] - 1.1, lines[0].get_center()[1] - 0.2, 0])
        jpill = call_pill("judge call", font_size=26).move_to(card_panel.get_corner(UR) + LEFT * 1.2 + DOWN * 0.38)
        ch1 = arrow_chip("missing score", "5").move_to([-3.2, -2.2, 0])
        ch2 = arrow_chip("no winner", "higher score wins").move_to([2.6, -2.2, 0])
        c1 = Line(card_panel.get_bottom() + LEFT * 2.2, ch1.rect.get_top(), color=GRAPH, stroke_width=2.5)
        c2 = Line(card_panel.get_bottom() + RIGHT * 2.2, ch2.rect.get_top(), color=GRAPH, stroke_width=2.5)

        with self.beat("b02") as b:
            self.play(FadeOut(query), FadeOut(pro_b), FadeOut(con_b), FadeOut(pro_l), FadeOut(con_l),
                      FadeOut(pro_pill), FadeOut(con_pill), FadeOut(sees), FadeOut(sees_lab),
                      ReplacementTransform(judge.rect, card_panel), FadeOut(judge[1]), run_time=0.8)
            self.play(FadeIn(card_title), FadeIn(jpill, shift=LEFT * 0.1), run_time=0.4)
            atw(b, "pro", off=-0.1)
            self.play(Write(lines[0]), run_time=0.8)
            atw(b, "con", off=-0.1)
            self.play(Write(lines[1]), run_time=0.8)
            atw(b, "winner", off=-0.1)
            self.play(Write(lines[2]), run_time=0.8)
            atw(b, "commentary", off=-0.1)
            self.play(Write(lines[3]), run_time=0.9)
            atw(b, "zero", off=-0.1)
            self.play(FadeIn(range_lab, shift=LEFT * 0.1), Indicate(lines[0][-8:], color=HILITE), Indicate(lines[1][-8:], color=HILITE),
                      run_time=0.8)
            b.wait_until("fallback")
            self.play(Create(c1), FadeIn(ch1, shift=UP * 0.15), run_time=0.7)
            atw(b, "winner", 2, off=-0.6)
            self.play(Create(c2), FadeIn(ch2, shift=UP * 0.15), run_time=0.7)

        # ------------------------------------------------------------------ b03: three rounds
        ry = [1.5, -0.1, -1.7]
        rows = [trio_row().move_to([-0.6, y, 0]) for y in ry]
        rlabs = [T(f"round {i + 1}", 30, MUTED).move_to([-5.0, y, 0]) for i, y in enumerate(ry)]
        arr = [Arrow([-0.6, ry[i] - 0.42, 0], [-0.6, ry[i + 1] + 0.42, 0], color=DOC, buff=0.0, stroke_width=5)
               for i in range(2)]
        alab = [T("arguments + judge said", 26, DOC).move_to([-0.35 + 1.75, (ry[i] + ry[i + 1]) / 2, 0]) for i in range(2)]
        counter = CallMeter("round", font_size=LABEL, start=1, color=HILITE).move_to([3.6, 2.7, 0])

        with self.beat("b03") as b:
            self.play(FadeOut(card_panel), FadeOut(card_title), FadeOut(jpill), FadeOut(range_lab), FadeOut(c1),
                      FadeOut(c2), FadeOut(ch1), FadeOut(ch2), *[FadeOut(l) for l in lines],
                      FadeIn(rows[0], scale=1.3), FadeIn(rlabs[0], shift=RIGHT * 0.1), FadeIn(counter),
                      run_time=0.9)
            b.wait_until("carry")
            self.play(Create(arr[0]), FadeIn(alab[0], shift=UP * 0.1), FadeIn(rows[1], shift=DOWN * 0.3),
                      FadeIn(rlabs[1], shift=RIGHT * 0.1), counter.set_to(2, 0.7), run_time=0.8)
            atw(b, "strongest", off=-0.1)
            self.play(Indicate(rows[1].pro.label, color=HILITE), Indicate(rows[1].con.label, color=HILITE),
                      run_time=0.9)
            b.wait_until("three")
            self.play(Create(arr[1]), FadeIn(alab[1], shift=UP * 0.1), FadeIn(rows[2], shift=DOWN * 0.3),
                      FadeIn(rlabs[2], shift=RIGHT * 0.1), counter.set_to(3, 0.7), run_time=0.8)

        # ------------------------------------------------------------------ b04: synthesis
        syn = call_pill("synthesis call", font_size=26).move_to([4.3, -0.1, 0])
        bal = Chip("balanced answer", PROJ, filled=True, font_size=BODY).move_to([4.3, -1.8, 0])
        conv = [Arrow(r.get_right() + LEFT * 1.5 + RIGHT * 0.1, syn.get_left() + LEFT * 0.05 + UP * ((1 - i) * 0.2), color=GRAPH,
                      buff=0.05, stroke_width=4) for i, r in enumerate(rows)]
        to_ans = Arrow(syn.get_bottom(), bal.get_top(), color=PROJ, buff=0.08, stroke_width=5)
        meter = CallMeter("LLM calls", cap=10, font_size=LABEL)
        cap = Tx(r"3 \times 3 + 1", size=44, color=INK)
        bottom = VGroup(meter, cap).arrange(RIGHT, buff=0.9).move_to([-1.2, -2.9, 0])

        with self.beat("b04") as b:
            self.play(FadeOut(counter), FadeOut(arr[0]), FadeOut(arr[1]), *[FadeOut(a) for a in alab],
                      *[m.animate.shift(LEFT * 1.5) for m in rows], *[FadeOut(m) for m in rlabs],
                      LaggedStart(*[Create(c) for c in conv], lag_ratio=0.25), FadeIn(syn, shift=LEFT * 0.2),
                      run_time=1.4)
            atw(b, "balanced", off=-0.2)
            self.play(Create(to_ans), FadeIn(bal, shift=UP * 0.2), run_time=0.8)
            b.wait_until("calls")
            order = []
            for r in rows:
                order += [r.pro, r.con, r.jdg]
            self.play(FadeIn(meter), FadeIn(cap, shift=UP * 0.1), run_time=0.3)
            self.play(meter.set_to(10, 1.5),
                      LaggedStart(*[Indicate(c.label, color=HILITE, scale_factor=1.3) for c in order]
                                  + [Indicate(syn.label, color=HILITE, scale_factor=1.3)], lag_ratio=0.1),
                      run_time=1.5)
            end_motto(self, b, "Two sides, one judge, one synthesis.")

import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *
from scenes._shared import *

# small tree used by b01-b04 (illustrative node scores)
POS = {"R": (0.0, 2.45), "A": (-2.5, 0.9), "B": (2.5, 0.9), "A1": (-4.2, -0.8), "A2": (-0.8, -0.8)}
EDGES = [("R", "A"), ("R", "B"), ("A", "A1"), ("A", "A2")]

# 21-node tree of b05 (illustrative shape, deterministic layout); WR = illustrative win rates
CH = {0: [1, 2], 1: [3, 4], 2: [5, 6], 3: [7, 8], 4: [9], 5: [10, 11], 6: [12], 7: [13, 14], 8: [15],
      9: [16], 10: [17, 18], 12: [19], 13: [20]}
WR = {0: .62, 1: .55, 2: .68, 3: .58, 4: .49, 5: .72, 6: .41, 7: .62, 8: .47, 9: .44, 10: .77, 11: .52,
      12: .38, 13: .66, 14: .43, 15: .50, 16: .41, 17: .61, 18: .84, 19: .35, 20: .57}
BEST5 = [0, 2, 5, 10, 18]       # follows the highest win rate at every step (checked below)


def layout5():
    raw, ctr = {}, [0]

    def go(n, d):
        ks = CH.get(n, [])
        if ks:
            us = [go(k, d + 1) for k in ks]
            u = sum(us) / len(us)
        else:
            u = ctr[0]
            ctr[0] += 1
        raw[n] = (u, d)
        return u
    go(0, 0)
    umax = max(u for u, _ in raw.values())
    return {n: ((u - umax / 2) * 1.4, 2.6 - 1.0 * d) for n, (u, d) in raw.items()}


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


class Stat(VGroup):
    """`visits n · wins w` label driven by two ValueTrackers; anchored so it grows away from the node."""

    def __init__(self, v, w, anchor, edge, size=22):
        super().__init__()
        self.tv, self.tw = ValueTracker(v), ValueTracker(w)
        self.nv = DecimalNumber(v, num_decimal_places=0, font_size=size, color=INK)
        self.nw = DecimalNumber(w, num_decimal_places=1, font_size=size, color=INK)
        self.nv.add_updater(lambda m: m.set_value(round(self.tv.get_value())))
        self.nw.add_updater(lambda m: m.set_value(self.tw.get_value()))
        self.add(T("visits", size, MUTED), self.nv, T("\u00b7 wins", size, MUTED), self.nw)
        self.anchor, self.edge = np.array(anchor, dtype=float), edge
        self.arrange(RIGHT, buff=0.1)
        self.move_to(self.anchor, aligned_edge=edge)

        def place(m):
            m.arrange(RIGHT, buff=0.1)
            m.move_to(self.anchor, aligned_edge=self.edge)
        self.add_updater(place)

    def tick(self, dv=0.0, dw=0.0, run_time=0.5):
        return AnimationGroup(self.tv.animate.set_value(self.tv.get_value() + dv),
                              self.tw.animate.set_value(self.tw.get_value() + dw), run_time=run_time)


def light(chip):
    return AnimationGroup(chip.box.animate.set_stroke(HILITE).set_fill(HILITE, 0.15),
                          chip.label.animate.set_color(HILITE))


def settle(chip):
    return AnimationGroup(chip.box.animate.set_stroke(MUTED).set_fill(MUTED, 0.05),
                          chip.label.animate.set_color(MUTED))


class S08_MonteCarlo(NarratedScene):
    def construct(self):
        header = SectionHeader("Part 2 · Trees", "MCTS")
        N = {"R": thought_node("N0", 0.35, ROW)}
        for k in ("A", "B", "A1"):
            N[k] = thought_node("", 0.3, GRAPH)
        N["A2"] = thought_node("", 0.3, DOC)
        for k, p in POS.items():
            N[k].move_to([*p, 0])
        E = {(p, c): connect(N[p], N[c]) for p, c in EDGES}
        c_of = lambda k: N[k].get_center()
        stat = {
            "R": Stat(0, 0.0, c_of("R") + RIGHT * 0.55, LEFT),
            "A": Stat(2, 1.3, c_of("A") + LEFT * 0.5, RIGHT),
            "B": Stat(1, 0.6, c_of("B") + RIGHT * 0.5, LEFT),
            "A1": Stat(1, 0.5, c_of("A1") + DOWN * 0.55, ORIGIN),
            "A2": Stat(0, 0.0, c_of("A2") + DOWN * 0.55, ORIGIN),
        }
        chips = [Chip(n, FAINT, font_size=24) for n in ("Select", "Expand", "Simulate", "Backpropagate")]
        for c in chips:
            c.label.set_color(MUTED)
            c.label.set_z_index(2)
        phase = VGroup(*chips).arrange(RIGHT, buff=0.4).move_to([0, -3.0, 0])

        # ------------------------------------------------------------------ b01
        with self.beat("b01") as b:
            q_lbl = T("query", 24, ROW).next_to(N["R"], UP, buff=0.12)
            self.play(FadeIn(header, shift=DOWN * 0.2), FadeIn(N["R"], scale=0.4), FadeIn(q_lbl),
                      FadeIn(stat["R"]), run_time=0.9)
            # teaser: the tree grows one node at a time (ghosts, gone before the defaults)
            ghosts = []
            for k, (p, c) in zip(("A", "B", "A1"), (("R", "A"), ("R", "B"), ("A", "A1"))):
                g = VGroup(DashedVMobject(Circle(radius=0.3, stroke_color=GRAPH, stroke_width=3), num_dashes=14)
                           .move_to(N[k]), connect(N[p], N[k], FAINT, 2.5))
                ghosts.append(g)
            for g, t in zip(ghosts, (1.6, 2.2, 2.8)):
                upto(b, t, FadeIn(g, scale=0.7))
            upto(b, b.mark("defaults") - 0.1, FadeOut(*ghosts))
            ch = VGroup(Chip("20 simulations", GRAPH, font_size=30),
                        Chip("2 children max", GRAPH, font_size=30),
                        Chip("c = 1.414", GRAPH, font_size=30)).arrange(RIGHT, buff=0.5).move_to([0, 0.3, 0])
            upto(b, b.mark("defaults") + 0.9, LaggedStart(*[FadeIn(c, shift=UP * 0.25) for c in ch], lag_ratio=0.35))
            upto(b, b.at_word("twenty") + 0.5, Indicate(ch[0].label, color=HILITE))
            upto(b, b.at_word("children") + 0.5, Indicate(ch[1].label, color=HILITE))
            upto(b, b.at_word("constant") + 0.8, Indicate(ch[2].label, color=HILITE))
            self.defaults_chips = ch

        # ------------------------------------------------------------------ b02
        with self.beat("b02") as b:
            self.play(FadeOut(self.defaults_chips),
                      LaggedStart(FadeIn(N["A"], scale=0.5), FadeIn(N["B"], scale=0.5), FadeIn(N["A1"], scale=0.5),
                                  lag_ratio=0.25),
                      *[Create(E[e]) for e in EDGES[:3]],
                      FadeIn(stat["A"]), FadeIn(stat["B"]), FadeIn(stat["A1"]),
                      stat["R"].tick(3, 1.9, run_time=0.9), run_time=0.9)
            upto(b, 1.9, LaggedStart(*[FadeIn(c, shift=UP * 0.2) for c in chips], lag_ratio=0.25))
            upto(b, b.mark("select"))
            self.play(light(chips[0]), N["R"].circle.animate.set_stroke(HILITE), run_time=0.5)
            upto(b, b.at_word("walk") + 0.2)
            pulse = Dot(c_of("R"), radius=0.12, color=HILITE)
            self.add(pulse)
            upto(b, b.at_word("root") + 0.2, pulse.animate.move_to(c_of("A")),
                 E[("R", "A")].animate.set_color(HILITE))
            self.remove(pulse)
            self.play(N["A"].circle.animate.set_stroke(HILITE), run_time=0.3)
            badges = VGroup(*[T("UCB1", 22, GRAPH).move_to(c_of(k) + UP * 0.58) for k in ("A", "B")])
            upto(b, b.at_word("choosing") + 0.6, FadeIn(badges, shift=DOWN * 0.1))
            upto(b, b.at_word("one") + 0.3, Indicate(badges[0], color=HILITE), Indicate(badges[1], color=HILITE))
            upto(b, b.at_word("until") + 0.1, FadeOut(badges[1]), badges[0].animate.set_color(HILITE))
            ghost = VGroup(DashedVMobject(Circle(radius=0.3, stroke_color=FAINT, stroke_width=3), num_dashes=14)
                           .move_to(N["A2"]), DashedLine(N["A"].get_center() + (c_of("A2") - c_of("A")) * 0.2,
                                                         c_of("A2") - (c_of("A2") - c_of("A")) * 0.2,
                                                         color=FAINT, stroke_width=2.5))
            grow = T("can still grow", 22, MUTED).move_to(c_of("A2") + DOWN * 0.55)
            upto(b, b.at_word("grow") - 0.2, FadeIn(ghost), FadeIn(grow))
            upto(b, b.mark("expand"))
            pill = call_pill("call").move_to((c_of("A") + c_of("A2")) / 2 + RIGHT * 0.0)
            self.play(light(chips[1]), settle(chips[0]), FadeOut(grow), FadeOut(badges[0]),
                      FadeIn(pill, scale=0.7), run_time=0.5)
            upto(b, b.at_word("call") + 0.0)
            upto(b, b.at_word("call") + 0.7, Indicate(pill, color=HILITE))
            temp = T("temperature 0.8", 24, DOC).move_to([1.6, -0.8, 0])
            upto(b, b.at_word("temperature") + 0.5, FadeIn(temp, shift=LEFT * 0.2))
            upto(b, b.at_word("writes") - 0.05)
            self.play(FadeOut(ghost), FadeOut(pill, scale=0.6), FadeIn(N["A2"], scale=0.5), Create(E[("A", "A2")]),
                      FadeIn(stat["A2"]), run_time=0.8)

        # ------------------------------------------------------------------ b03
        with self.beat("b03") as b:
            not_rand = T("not a random rollout", 24, MUTED).move_to(chips[2].get_top() + UP * 0.4)
            self.play(FadeOut(temp), FadeIn(not_rand, shift=DOWN * 0.15), run_time=0.7)
            upto(b, b.mark("sim") - 0.1, Indicate(N["A2"].circle, color=DOC))
            pill = call_pill("call").move_to(c_of("A2") + RIGHT * 1.35)
            self.play(light(chips[2]), settle(chips[1]), FadeIn(pill, scale=0.7), run_time=0.5)
            upto(b, b.at_word("zero") - 0.1, Indicate(pill, color=HILITE))
            score = T("0.8", 30, PROJ, weight=BOLD).move_to(c_of("A2") + RIGHT * 0.95)
            self.play(FadeOut(pill, scale=0.6), FadeIn(score, scale=0.6), N["A2"].circle.animate.set_stroke(PROJ),
                      run_time=0.5)
            upto(b, b.mark("back"))
            self.play(light(chips[3]), settle(chips[2]), FadeOut(not_rand), run_time=0.5)
            pulse = Dot(c_of("A2"), radius=0.12, color=HILITE)
            self.add(pulse)
            path = [("A2", "A"), ("A", "R")]
            for c_, p_ in path:
                self.play(pulse.animate.move_to(c_of(p_)), E[(p_, c_)].animate.set_color(HILITE), run_time=0.6)
            self.play(FadeOut(pulse), run_time=0.2)
            upto(b, b.at_word("ancestor") + 0.2)
            t = b.elapsed()
            for i, k in enumerate(("A2", "A", "R")):
                upto(b, t + 0.33 * (i + 1) + 0.05, stat[k].tick(dv=1, run_time=0.3), Indicate(stat[k], color=HILITE))
            upto(b, b.at_word("score") - 0.05)
            t = b.elapsed()
            for i, k in enumerate(("A2", "A", "R")):
                upto(b, t + 0.35 * (i + 1) + 0.05, stat[k].tick(dw=0.8, run_time=0.3), Indicate(stat[k], color=HILITE))
            self.small = VGroup(*N.values(), *E.values(), *stat.values(), score, q_lbl)

        # ------------------------------------------------------------------ b04
        with self.beat("b04") as b:
            F = Tx(r"\frac{w}{n}", r"+", r"c\sqrt{\frac{\ln N}{n}}", size=84).move_to([0, 0.5, 0])
            ucb = T("UCB1", 28, MUTED).next_to(F, UP, buff=0.5)
            self.play(FadeOut(self.small), FadeOut(phase), run_time=0.6)
            upto(b, 2.2, Write(F), FadeIn(ucb))
            upto(b, b.mark("exploit"))
            u1 = Line(F[0].get_corner(DL) + DOWN * 0.15 + LEFT * 0.05, F[0].get_corner(DR) + DOWN * 0.15 + RIGHT * 0.05,
                      color=PROJ, stroke_width=6)
            l1 = T("average score", 26, PROJ).next_to(u1, DOWN, buff=0.2)
            upto(b, b.mark("exploit") + 0.7, Create(u1), FadeIn(l1, shift=UP * 0.15))
            upto(b, b.mark("explore"))
            u2 = Line(F[2].get_corner(DL) + DOWN * 0.15 + LEFT * 0.05, F[2].get_corner(DR) + DOWN * 0.15 + RIGHT * 0.05,
                      color=HILITE, stroke_width=6)
            l2 = T("grows when n is small", 26, HILITE).next_to(u2, DOWN, buff=0.2)
            upto(b, b.mark("explore") + 0.7, Create(u2), FadeIn(l2, shift=UP * 0.15))
            inf = Tx(r"n = 0 \; \text{gives} \; \infty", size=48, color=INK).move_to([0, -2.55, 0])
            upto(b, b.at_word("unvisited") + 0.2)
            upto(b, b.at_word("infinity") + 0.5, FadeIn(inf, shift=UP * 0.2))
            upto(b, b.at_word("tried") + 0.1, Indicate(inf, color=HILITE))
            self.formula = VGroup(F, ucb, u1, l1, u2, l2, inf)

        # ------------------------------------------------------------------ b05
        with self.beat("b05") as b:
            P5 = layout5()
            N5 = {n: thought_node(f"{WR[n]:.2f}", 0.3, ROW if n == 0 else GRAPH, font_size=22).move_to([*p, 0])
                  for n, p in P5.items()}
            for n, nd in N5.items():
                nd.text.set_color(INK)
            E5 = {(p, c): connect(N5[p], N5[c]) for p, ks in CH.items() for c in ks}
            cur = 0
            for nxt in BEST5[1:]:
                assert nxt == max(CH[cur], key=lambda k: WR[k])
                cur = nxt
            depth = lambda n: round(2.6 - P5[n][1])
            by_d = {}
            for n in N5:
                by_d.setdefault(depth(n), []).append(n)
            tree5 = VGroup(*E5.values(), *N5.values())
            self.play(FadeOut(self.formula), run_time=0.5)
            self.play(LaggedStart(*[AnimationGroup(*[Create(E5[(p, c)]) for p, ks in CH.items() for c in ks if depth(c) == d],
                                                   *[FadeIn(N5[n], scale=0.5) for n in by_d[d]])
                                    for d in range(6)], lag_ratio=0.5), run_time=0.9 + 0.5 * 5 * 0.5 + 0.2)
            upto(b, b.at_word("walks") - 0.1, N5[0].circle.animate.set_stroke(HILITE))
            for i in range(1, len(BEST5)):
                a_, c_ = BEST5[i - 1], BEST5[i]
                upto(b, b.at_word("walks") + 1.0 * i + 0.1,
                     E5[(a_, c_)].animate.set_color(HILITE).set_stroke(width=6), N5[c_].circle.animate.set_stroke(HILITE))
            upto(b, b.mark("final") - 0.1)
            leaf = N5[BEST5[-1]]
            fpill = call_pill("call").move_to(leaf.get_center() + DOWN * 0.95)
            farr = arrow(leaf.get_center() + DOWN * 0.38, fpill.get_top() + UP * 0.05, HILITE)
            fin = Chip("final answer", PROJ, filled=True, font_size=LABEL).move_to(fpill.get_center() + RIGHT * 2.85)
            farr2 = arrow(fpill.get_right() + RIGHT * 0.1, fin.get_left() + LEFT * 0.1)
            upto(b, b.mark("final") + 0.7, GrowArrow(farr), FadeIn(fpill, shift=DOWN * 0.15))
            upto(b, b.at_word("answer") + 0.3, GrowArrow(farr2), FadeIn(fin, shift=RIGHT * 0.3))
            upto(b, b.mark("count") - 0.45)
            big_t = ValueTracker(0)
            big = DecimalNumber(0, num_decimal_places=0, font_size=170, color=HILITE).move_to([0, 0.55, 0])
            big.add_updater(lambda m: m.set_value(round(big_t.get_value())).move_to([0, 0.55, 0]))
            self.add(big)
            cap = VGroup(Tx(r"20 \times 2 + 1", size=44), T("LLM calls", 34, MUTED)).arrange(RIGHT, buff=0.4)
            cap.move_to([0, -1.1, 0])
            self.play(FadeOut(farr, fpill, farr2, fin, tree5), run_time=0.45)
            self.play(big_t.animate.set_value(40), FadeIn(cap, shift=UP * 0.15), run_time=1.4)
            upto(b, b.at_word("plus") + 0.2)
            self.play(big_t.animate.set_value(41), Indicate(cap[0], color=HILITE), run_time=0.6)
            upto(b, b.mark("motto") - 0.4)
            big.clear_updaters()
            self.play(FadeOut(big, cap), run_time=0.4)
            m = motto("Let the scores decide where to look next.")
            self.play(Write(m), run_time=0.9)
            b.wait(max(0.0, b.remaining() - 0.5))
            self.play(FadeOut(*self.mobjects), run_time=max(0.4, min(0.6, b.remaining())))

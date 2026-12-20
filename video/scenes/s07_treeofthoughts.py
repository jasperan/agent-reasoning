import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *
from scenes._shared import *
from script import TOT_RAW_SCORES

# level columns and node positions. Scores (TOT_RAW_SCORES) are the real raw run; which parent
# produced which child at levels 2 and 3 is illustrative.
LX = [-1.7, 1.8, 5.2]
POS = {
    "q": (-5.2, 0.0),
    "a": (LX[0], 1.3), "b": (LX[0], -1.3),
    "c1": (LX[1], 1.9), "c2": (LX[1], -0.2), "c3": (LX[1], -1.85),
    "d1": (LX[2], 2.0), "d2": (LX[2], 0.8), "d3": (LX[2], -0.5), "d4": (LX[2], -1.85),
}
SCORE = {"a": TOT_RAW_SCORES[0][0], "b": TOT_RAW_SCORES[0][1],
         "c1": TOT_RAW_SCORES[1][0], "c2": TOT_RAW_SCORES[1][1], "c3": TOT_RAW_SCORES[1][2],
         "d1": TOT_RAW_SCORES[2][0], "d2": TOT_RAW_SCORES[2][1], "d3": TOT_RAW_SCORES[2][2],
         "d4": TOT_RAW_SCORES[2][3]}
EDGES = [("q", "a"), ("q", "b"), ("a", "c1"), ("b", "c2"), ("b", "c3"),
         ("c1", "d1"), ("c1", "d2"), ("c2", "d3"), ("c2", "d4")]
BEST = ["q", "a", "c1", "d1"]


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


def score_label(node, val, color=INK):
    t = T(f"{val:.1f}", 26, color).next_to(node, UP, buff=0.12)
    t.set_stroke(BLACK, width=6, background=True)     # hides the faint level guide behind it
    return t


class S07_TreeOfThoughts(NarratedScene):
    def construct(self):
        header = SectionHeader("Part 2 · Trees", "Tree of Thoughts")
        N = {k: thought_node("", 0.34, ROW if k == "q" else GRAPH).move_to([*p, 0]) for k, p in POS.items()}
        E = {(p, c): connect(N[p], N[c]) for p, c in EDGES}
        S = {k: score_label(N[k], v) for k, v in SCORE.items()}
        meter = CallMeter("LLM calls").move_to([-4.55, 2.3, 0])

        def dots_above(keys):
            return VGroup(*[call_dot().move_to(N[k].get_center() + UP * 0.6) for k in keys])

        # ------------------------------------------------------------------ b01
        with self.beat("b01") as b:
            w_chip = Chip("width 2", GRAPH, font_size=28).move_to([-5.2, 0.95, 0])
            d_chip = Chip("depth 3", GRAPH, font_size=28).move_to([-5.2, 1.6, 0])
            q_lbl = T("query", 24, ROW).next_to(N["q"], DOWN, buff=0.12)
            self.play(FadeIn(header, shift=DOWN * 0.2), FadeIn(N["q"], scale=0.4), FadeIn(q_lbl), run_time=0.8)
            upto(b, b.at_word("commits"), Indicate(N["q"], color=HILITE))
            upto(b, b.at_word("width") + 0.3, FadeIn(w_chip, shift=DOWN * 0.2))
            upto(b, b.at_word("depth") + 0.3, FadeIn(d_chip, shift=DOWN * 0.2))
            upto(b, b.mark("bfs"))
            guides, glabels = VGroup(), VGroup()
            for i, x in enumerate(LX):
                guides.add(Line([x, 2.75, 0], [x, -2.55, 0], color=FAINT, stroke_width=2))
                glabels.add(T(f"level {i + 1}", 24, MUTED).move_to([x, 3.05, 0]))
            self.play(LaggedStart(*[AnimationGroup(Create(g), FadeIn(l, shift=DOWN * 0.15))
                                    for g, l in zip(guides, glabels)], lag_ratio=0.35),
                      run_time=max(0.6, b.remaining() + 0.1))

        # ------------------------------------------------------------------ b02
        with self.beat("b02") as b:
            self.add(meter)
            self.play(FadeIn(meter, shift=DOWN * 0.2), run_time=0.6)
            fork = call_pill("call").move_to([-3.45, 0.0, 0])
            upto(b, 1.5, FadeIn(fork, shift=RIGHT * 0.2))
            upto(b, 2.4, Indicate(fork, color=HILITE))
            ghosts = VGroup(*[DashedVMobject(Circle(radius=0.34, stroke_color=FAINT, stroke_width=3), num_dashes=14)
                              .move_to(N[k]) for k in ("a", "b")])
            upto(b, b.mark("expand") - 0.1, FadeIn(ghosts))
            # one call, two children
            dots = [call_dot().move_to(fork.get_center()) for _ in range(2)]
            self.add(*dots)
            self.play(FadeOut(fork, run_time=0.15), FadeOut(ghosts, run_time=0.3),
                      meter.set_to(1, 0.4), run_time=0.4)
            moves = [d.animate.move_to(N[k].get_center()) for d, k in zip(dots, ("a", "b"))]
            self.play(*moves, Create(E[("q", "a")]), Create(E[("q", "b")]),
                      FadeIn(N["a"], scale=0.5), FadeIn(N["b"], scale=0.5), run_time=0.8)
            self.play(FadeOut(*dots), run_time=0.25)
            upto(b, b.at_word("children") + 0.2, Indicate(N["a"], color=HILITE), Indicate(N["b"], color=HILITE))
            upto(b, b.mark("score"))
            sd = dots_above(["a", "b"])
            upto(b, b.mark("score") + 0.7, FadeIn(sd[0], scale=0.5), meter.set_to(2, 0.5))
            upto(b, b.mark("score") + 1.5, FadeIn(sd[1], scale=0.5), meter.set_to(3, 0.5))
            upto(b, b.at_word("number"), Indicate(sd[0]), Indicate(sd[1]))
            upto(b, b.at_word("zero"), )
            upto(b, b.at_word("zero") + 0.35, FadeOut(sd[0], run_time=0.2), FadeIn(S["a"], scale=0.6))
            upto(b, b.at_word("one") + 0.35, FadeOut(sd[1], run_time=0.2), FadeIn(S["b"], scale=0.6))

        # ------------------------------------------------------------------ b03
        with self.beat("b03") as b:
            cap = Mono("keep top width", 22, MUTED).move_to([-1.7, 2.55, 0])
            self.play(FadeIn(cap, shift=DOWN * 0.15), run_time=0.6)
            upto(b, b.mark("sort"))
            upto(b, b.mark("sort") + 0.9, Indicate(S["a"], color=HILITE), Indicate(S["b"], color=HILITE))
            upto(b, b.at_word("keep") + 0.1)
            cap2 = Mono("width 2: keep both", 22, PROJ).move_to([-1.7, 2.55, 0])
            self.play(N["a"].circle.animate.set_stroke(PROJ), N["b"].circle.animate.set_stroke(PROJ),
                      FadeOut(cap), FadeIn(cap2), run_time=0.6)
            legend = T("pruned", 22, HOT).set_stroke(BLACK, width=6, background=True).move_to([0.8, 2.55, 0])
            upto(b, b.at_word("mark") + 0.3, FadeIn(legend, shift=LEFT * 0.2))
            upto(b, b.mark("level2"))
            # level two: two parents each make a call
            src = VGroup(call_dot().move_to(N["a"].get_center() + RIGHT * 0.6),
                         call_dot().move_to(N["b"].get_center() + RIGHT * 0.6))
            self.play(FadeIn(src, scale=0.6), meter.set_to(5, 0.7), FadeOut(cap2), run_time=0.7)
            kids = [("a", ["c1"]), ("b", ["c2", "c3"])]
            fly = []
            for (p, ks), s in zip(kids, src):
                for k in ks:
                    d = s.copy()
                    self.add(d)
                    fly.append((d, k))
            self.remove(src)
            self.play(*[d.animate.move_to(N[k].get_center()) for d, k in fly],
                      *[Create(E[(p, k)]) for p, ks in kids for k in ks],
                      *[FadeIn(N[k], scale=0.5) for _, ks in kids for k in ks], run_time=0.9)
            self.play(FadeOut(*[d for d, _ in fly]), run_time=0.25)
            upto(b, b.at_word("scored") - 0.1)
            sd = dots_above(["c1", "c2", "c3"])
            self.play(FadeIn(sd, lag_ratio=0.3), meter.set_to(9, 0.8), run_time=0.8)
            upto(b, b.at_word("again") + 0.5, FadeOut(sd, run_time=0.2),
                 LaggedStart(*[FadeIn(S[k], scale=0.6) for k in ("c1", "c2", "c3")], lag_ratio=0.3))
            upto(b, b.mark("prune"))
            self.play(legend.animate.move_to(N["c3"].get_center() + DOWN * 0.55),
                      N["c1"].circle.animate.set_stroke(PROJ), N["c2"].circle.animate.set_stroke(PROJ),
                      N["c3"].circle.animate.set_stroke(HOT), S["c3"].animate.set_color(HOT), run_time=0.7)
            self.play(N["c3"].animate.set_opacity(0.25), E[("b", "c3")].animate.set_stroke(opacity=0.25),
                      S["c3"].animate.set_opacity(0.45), run_time=0.6)
            self.pruned_tags = [legend]

        # ------------------------------------------------------------------ b04
        with self.beat("b04") as b:
            src = VGroup(call_dot().move_to(N["c1"].get_center() + RIGHT * 0.6),
                         call_dot().move_to(N["c2"].get_center() + RIGHT * 0.6))
            self.play(FadeIn(src, scale=0.6), meter.set_to(11, 0.6), run_time=0.6)
            kids = [("c1", ["d1", "d2"]), ("c2", ["d3", "d4"])]
            fly = []
            for (p, ks), s in zip(kids, src):
                for k in ks:
                    d = s.copy()
                    self.add(d)
                    fly.append((d, k))
            self.remove(src)
            self.play(*[d.animate.move_to(N[k].get_center()) for d, k in fly],
                      *[Create(E[(p, k)]) for p, ks in kids for k in ks],
                      *[FadeIn(N[k], scale=0.5) for _, ks in kids for k in ks], run_time=0.8)
            self.play(FadeOut(*[d for d, _ in fly]), run_time=0.2)
            sd = dots_above(["d1", "d2", "d3", "d4"])
            upto(b, 2.0, FadeIn(sd, lag_ratio=0.25), meter.set_to(15, 1.0))
            upto(b, 2.5, FadeOut(sd, run_time=0.2),
                 LaggedStart(*[FadeIn(S[k], scale=0.6) for k in ("d1", "d2", "d3", "d4")], lag_ratio=0.25))
            # ties: keep the first two, prune the rest
            tags = [T("pruned", 22, HOT).set_stroke(BLACK, width=6, background=True).move_to(N[k].get_center() + LEFT * 0.75 + DOWN * 0.5) for k in ("d3", "d4")]
            upto(b, 3.2,
                 *[N[k].circle.animate.set_stroke(PROJ) for k in ("d1", "d2")],
                 *[N[k].circle.animate.set_stroke(HOT) for k in ("d3", "d4")],
                 *[FadeIn(t, shift=UP * 0.1) for t in tags])
            self.play(*[N[k].animate.set_opacity(0.25) for k in ("d3", "d4")],
                      *[E[("c2", k)].animate.set_stroke(opacity=0.25) for k in ("d3", "d4")],
                      *[S[k].animate.set_opacity(0.45) for k in ("d3", "d4")], run_time=0.5)
            # best path lights up from the root to the first survivor
            upto(b, b.at_word("first", 1) + 0.0)
            t0 = b.elapsed()
            span = max(0.8, b.at_word("path") + 0.4 - t0)
            steps = []
            for i in range(3):
                steps.append(AnimationGroup(E[(BEST[i], BEST[i + 1])].animate.set_color(HILITE),
                                            N[BEST[i + 1]].circle.animate.set_stroke(HILITE)))
            self.play(N["q"].circle.animate.set_stroke(HILITE),
                      Succession(*steps, run_time=span), run_time=span)
            upto(b, b.mark("final"))
            # trace -> final call -> answer, along the bottom band
            cx = [-5.4, -4.1, -2.8, -1.5]
            chain = [N[k].copy() for k in BEST]
            self.add(*chain)
            tree_dim = [N[k].animate.set_opacity(0.3) for k in POS if k not in ("d3", "d4", "c3")]
            self.play(*[c.animate.move_to([x, -3.0, 0]) for c, x in zip(chain, cx)],
                      *tree_dim,
                      *[E[e].animate.set_stroke(opacity=0.3) for e in EDGES if e not in (("b", "c3"), ("c2", "d3"), ("c2", "d4"))],
                      *[S[k].animate.set_opacity(0.3) for k in S if k not in ("c3", "d3", "d4")],
                      run_time=0.8)
            c_edges = [connect(chain[i], chain[i + 1], HILITE) for i in range(3)]
            a_in = arrow([-1.05, -3.0, 0], [-0.25, -3.0, 0])
            logic = call_pill("logic engine").move_to([0.95, -3.0, 0])
            a_out = arrow([2.1, -3.0, 0], [2.95, -3.0, 0])
            fin = Chip("final answer", PROJ, filled=True, font_size=LABEL).move_to([4.5, -3.0, 0])
            upto(b, b.mark("final") + 1.5, *[Create(e) for e in c_edges], GrowArrow(a_in),
                 FadeIn(logic, shift=RIGHT * 0.2), meter.set_to(16, 0.6))
            upto(b, b.at_word("logic") + 0.1, Indicate(logic, color=HILITE))
            upto(b, b.at_word("answer", 1) + 0.0)
            upto(b, b.at_word("writes") + 0.6, GrowArrow(a_out), FadeIn(fin, shift=RIGHT * 0.3))
            self.final_stuff = VGroup(*chain, *c_edges, a_in, logic, a_out, fin)

        # ------------------------------------------------------------------ b05
        with self.beat("b05") as b:
            tree_all = VGroup(*N.values(), *E.values(), *S.values(), guides, glabels, *self.pruned_tags, *tags,
                              q_lbl)
            card = RoundedRectangle(corner_radius=0.2, width=5.6, height=3.9, stroke_color=FAINT, stroke_width=2,
                                    fill_color=BLACK, fill_opacity=0.92).move_to([-3.1, 0.15, 0])
            hdr = T("expands + scores", 24, MUTED).move_to(card.get_top() + DOWN * 0.45)
            rows = []
            texts = [("level 1", "1 + 2"), ("level 2", "2 + 4"), ("level 3", "2 + 4"), ("final", "1")]
            for i, (a_, b_) in enumerate(texts):
                l = T(a_ + ":", 28, MUTED).move_to([-4.9, 0.9 - 0.75 * i, 0], aligned_edge=LEFT)
                r = T(b_, 30, DOC, weight=BOLD).move_to([-2.2, 0.9 - 0.75 * i, 0], aligned_edge=LEFT)
                rows.append(VGroup(l, r))
            self.play(FadeOut(self.final_stuff, meter, w_chip, d_chip, tree_all), FadeIn(card), FadeIn(hdr), run_time=0.7)
            for i, w in enumerate(["One", "Two", "levels", "Plus"]):
                upto(b, b.at_word(w) + 0.3, FadeIn(rows[i], shift=RIGHT * 0.25))
            big_t = ValueTracker(0)
            big = DecimalNumber(0, num_decimal_places=0, font_size=150, color=HILITE).move_to([3.3, 0.7, 0])
            big.add_updater(lambda m: m.set_value(round(big_t.get_value())).move_to([3.3, 0.7, 0]))
            self.add(big)
            cap_big = T("LLM calls, width 2, depth 3", 26, MUTED).move_to([3.3, -0.55, 0])
            upto(b, b.mark("sixteen"))
            self.play(big_t.animate.set_value(16), FadeIn(cap_big, shift=UP * 0.15), run_time=1.0)
            quote = Chip("High token cost", MUTED, font_size=LABEL + 2).move_to([3.3, -1.7, 0])
            ul = Line(quote.get_left() + RIGHT * 0.35 + DOWN * 0.24, quote.get_right() + LEFT * 0.35 + DOWN * 0.24,
                      color=HOT, stroke_width=5)
            src_t = T("agent_metadata.py", 22, MUTED).next_to(quote, DOWN, buff=0.2)
            upto(b, b.mark("cost"))
            self.play(LaggedStart(FadeIn(quote, shift=UP * 0.2), AnimationGroup(Create(ul), FadeIn(src_t)),
                                  lag_ratio=0.5), run_time=0.7)
            upto(b, b.mark("motto") - 0.3)
            big.clear_updaters()
            self.play(FadeOut(card, hdr, *rows, big, cap_big, quote, ul, src_t), run_time=0.3)
            m = motto("Explore, score, prune, then write.")
            self.play(Write(m), run_time=0.9)
            b.wait(max(0.0, b.remaining() - 0.5))
            self.play(FadeOut(*self.mobjects), run_time=max(0.4, min(0.6, b.remaining())))

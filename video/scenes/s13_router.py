import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *
from scenes._shared import *
from script import ROUTING


# ------------------------------------------------------------------ local helpers
def mchip(text, color=GRAPH, size=SMALL):
    """Outlined pill with a monospace label."""
    lab = Mono(text, size, color)
    h = size / 22 * 0.56
    box = RoundedRectangle(corner_radius=h / 2, width=lab.width + 0.5, height=h, stroke_color=color,
                           stroke_width=2.5, fill_color=color, fill_opacity=0.1)
    lab.move_to(box)
    g = VGroup(box, lab)
    g.box, g.lab = box, lab
    return g


def panel(w, h, color=MUTED, fill="#0B0B0B"):
    return RoundedRectangle(corner_radius=0.12, width=w, height=h, stroke_color=color, stroke_width=2,
                            fill_color=fill, fill_opacity=1)


def hide(g):
    g.set_opacity(0)
    return g


def reveal(g, alpha=1.0):
    return LaggedStart(*[m.animate.set_opacity(alpha) for m in g], lag_ratio=0.12)


def line_of(cells_row, a=0, b=None):
    return VGroup(*[g for g in cells_row[a:b] if g is not None])


CATS = ["math", "logic", "creative", "factual", "multi_step", "code", "debate_worthy", "analogical",
        "philosophical", "planning", "general"]
TABLE_ROWS = [list(r) for r in ROUTING if r[0] in
              ("math", "logic", "creative", "factual", "code", "philosophical", "planning", "general")]
# keep the script's order: math logic creative factual code philosophical planning general
ORDER = ["math", "logic", "creative", "factual", "code", "philosophical", "planning", "general"]
TABLE_ROWS = [[c, dict(ROUTING)[c]] for c in ORDER]


class S13_Router(NarratedScene):
    def construct(self):
        play_chapter_card(self, "Part 3", "Putting it to work")
        header = SectionHeader("Part 3 · Choosing and composing", "MetaReasoningAgent")

        # ============================================================ b01
        q = Chip("your question", ROW, False, 28).move_to([-3.3, 1.85, 0])
        pill = call_pill("classify", 26).move_to([-0.2, 1.85, 0])
        box = RoundedRectangle(corner_radius=0.15, width=2.8, height=0.9, stroke_color=GRAPH, stroke_width=3,
                               fill_color=GRAPH, fill_opacity=0.12).move_to([3.2, 1.85, 0])
        blab = T("classifier", 28, INK).move_to(box)
        ar1 = Arrow(q.get_right(), pill.get_left(), buff=0.08, color=ROW, stroke_width=4, max_tip_length_to_length_ratio=0.3)
        ar2 = Arrow(pill.get_right(), box.get_left(), buff=0.08, color=GRAPH, stroke_width=4, max_tip_length_to_length_ratio=0.3)

        cat_chips = [mchip(c, GRAPH, 26) for c in CATS]
        rows = [cat_chips[0:4], cat_chips[4:8], cat_chips[8:11]]
        grid = VGroup()
        for r, ys in zip(rows, [0.5, -0.45, -1.4]):
            g = VGroup(*r).arrange(RIGHT, buff=0.3).move_to([0, ys, 0])
            grid.add(g)
        lit = cat_chips[9]  # planning (illustrative)
        conf = T("confidence", 28, MUTED).move_to([lit.get_x() - 2.0, -2.6, 0])
        reas = T("reason", 28, MUTED).move_to([lit.get_x() + 2.0, -2.6, 0])
        t1 = Line(lit.get_bottom(), conf.get_top() + UP * 0.05, color=MUTED, stroke_width=1.5)
        t2 = Line(lit.get_bottom(), reas.get_top() + UP * 0.05, color=MUTED, stroke_width=1.5)

        with self.beat("b01") as b:
            b.play(FadeIn(header), FadeIn(q, shift=RIGHT * 0.3), run_time=0.7)
            b.wait(b.until_word("question:"))
            b.play(Indicate(q.label, color=HILITE), run_time=0.6)
            b.wait(b.until_word("meta"))
            b.play(Create(ar2), FadeIn(box), FadeIn(blab), run_time=0.7)
            b.wait(b.until_word("one"))
            b.play(Create(ar1), FadeIn(pill, scale=0.7), run_time=0.6)
            b.wait_until("classify")
            b.play(LaggedStart(*[FadeIn(c, shift=UP * 0.3) for c in cat_chips], lag_ratio=0.1), run_time=1.5)
            b.wait(b.until_word("with"))
            b.play(lit.box.animate.set_color(HILITE), lit.lab.animate.set_color(HILITE), run_time=0.4)
            b.wait(b.until_word("confidence"))
            b.play(Create(t1), FadeIn(conf, shift=DOWN * 0.2), run_time=0.5)
            b.wait(b.until_word("reason."))
            b.play(Create(t2), FadeIn(reas, shift=DOWN * 0.2), run_time=0.5)

        # ============================================================ b02
        tab = RowTable(["category", "strategy"], TABLE_ROWS, font_size=22).move_to([-3.0, -0.2, 0])
        for r in range(tab.n_rows):
            tab.cell(r, 1).set_color(GRAPH)
        hide(tab.col(0))
        hide(tab.col(1))
        rect = tab.row_rect(0)
        y_row = lambda r: tab.frame.get_top()[1] - tab.row_h * (r + 1.5)

        def readout(r):
            cat, st = TABLE_ROWS[r]
            c = T(cat, 44, INK)
            a = Arrow(UP * 0.3, DOWN * 0.3, buff=0, color=GRAPH, stroke_width=4, max_tip_length_to_length_ratio=0.5)
            s = T(st, 48, GRAPH)
            g = VGroup(c, a, s).arrange(DOWN, buff=0.25).move_to([3.7, 0.0, 0])
            return g

        unrec = Chip("unrecognized", HOT, False, LABEL).move_to([3.6, y_row(7), 0])
        dash = DashedLine(unrec.get_left() + LEFT * 0.05, [tab.frame.get_right()[0] + 0.05, y_row(7), 0], color=HOT,
                          stroke_width=4, dash_length=0.15)
        dash.add_tip(tip_length=0.25)

        with self.beat("b02") as b:
            pipeline = VGroup(q, pill, box, blab, ar1, ar2, conf, reas, t1, t2)
            b.play(FadeOut(pipeline, shift=UP * 0.3), run_time=0.5)
            b.play(FadeOut(VGroup(*cat_chips), scale=0.25, target_position=tab.get_center()),
                   FadeIn(tab, scale=0.9), run_time=1.0)
            b.wait(b.until_word("category"))
            b.play(reveal(tab.col(0)), run_time=0.9)
            b.wait(b.until_word("strategy."))
            b.play(reveal(tab.col(1)), run_time=0.7)
            b.wait_until("table")
            cur = readout(0)
            b.play(FadeIn(rect), FadeIn(cur, shift=LEFT * 0.2), run_time=0.4)
            steps = [(1, "logic,", 0.0), (3, "factual,", 0.0), (4, "code,", 0.0), (5, "philosophical,", 0.55)]
            for r, w, off in steps:
                b.wait(b.until_word(w) + off)
                nxt = readout(r)
                b.play(rect.animate.move_to(tab.row_rect(r).get_center()), FadeOut(cur, shift=LEFT * 0.2),
                       FadeIn(nxt, shift=LEFT * 0.2), run_time=0.5)
                cur = nxt
            b.wait_until("general")
            gen = tab.row_rect(7, PROJ)
            b.play(FadeOut(cur), FadeOut(rect), FadeIn(gen), FadeIn(unrec, shift=LEFT * 0.3), run_time=0.5)
            b.play(Create(dash), run_time=0.6)
            b.wait(b.until_word("chain"))
            b.play(Indicate(tab.cell(7, 1), color=PROJ), run_time=0.8)

        # ============================================================ b03
        agent = RoundedRectangle(corner_radius=0.15, width=2.8, height=1.0, stroke_color=GRAPH, stroke_width=3,
                                 fill_color=GRAPH, fill_opacity=0.12).move_to([-4.2, 1.5, 0])
        alab = Mono("ToTAgent", 28, INK).move_to(agent)
        term = Terminal(["--- Delegating to ToTAgent ---", "[Step 1/3 - Exploring branches]"], title="MetaReasoningAgent",
                        font_size=24).move_to([2.3, 1.5, 0])
        hide(term.text)
        stream = Arrow(agent.get_right(), term.panel.get_left(), buff=0.1, color=GRAPH, stroke_width=5,
                       max_tip_length_to_length_ratio=0.3)
        stream_lab = T("one stream", 24, MUTED).next_to(stream, DOWN, buff=0.15)

        rpan = panel(11.0, 2.5, GRAPH, PANEL).move_to([0, -1.6, 0])
        rtitle = T("recommender", 30, MUTED).move_to(rpan.get_corner(UL) + RIGHT * 1.7 + DOWN * 0.45)
        nollm = Chip("no LLM call", PROJ, False, 26).move_to(rpan.get_corner(UR) + LEFT * 2.0 + DOWN * 0.5)
        kw = Mono("riddle|puzzle|jug", 30, INK)
        rtot = mchip("tot", GRAPH, 30)
        rrow = VGroup(kw, Arrow(LEFT * 0.7, RIGHT * 0.7, buff=0, color=GRAPH, stroke_width=4, max_tip_length_to_length_ratio=0.4), rtot)
        rrow.arrange(RIGHT, buff=0.5).move_to([0, -2.2, 0])

        with self.beat("b03") as b:
            b.play(FadeOut(VGroup(tab, gen, dash, unrec)), run_time=0.5)
            b.wait(b.until_word("agent"))
            b.play(FadeIn(agent, scale=0.85), FadeIn(alab, scale=0.85), run_time=0.5)
            b.wait(b.until_word("events"))
            self.add(term)
            b.play(FadeIn(term.panel), FadeIn(term.bar), run_time=0.4)
            b.play(reveal(term.line(0)), run_time=0.8)
            b.play(reveal(term.line(1)), run_time=0.7)
            b.wait(b.until_word("one"))
            b.play(Create(stream), FadeIn(stream_lab, shift=DOWN * 0.15), run_time=0.7)
            b.wait_until("reco")
            b.play(FadeIn(rpan), FadeIn(rtitle), run_time=0.5)
            b.wait(b.until_word("no"))
            b.play(FadeIn(nollm, shift=LEFT * 0.2), run_time=0.5)
            b.wait(b.until_word("keyword"))
            b.play(FadeIn(kw, shift=UP * 0.2), run_time=0.6)
            b.wait(b.until_word("scored"))
            b.play(Create(rrow[1]), FadeIn(rtot, shift=LEFT * 0.2), run_time=0.7)
            b.wait(b.until_word("regular"))
            b.play(Indicate(kw, color=HILITE), run_time=0.8)

        # ============================================================ b04
        labels = [T(s, 30, MUTED) for s in ("chain", "circuit", "ensemble")]
        tabs = VGroup(*labels).arrange(RIGHT, buff=1.8).move_to([0, 2.4, 0])

        def strat(name):
            return mchip(name, GRAPH, 28)
        dec, cot, refl = strat("decomposed"), strat("cot"), strat("reflection")
        dec.move_to([-3.4, 0.0, 0])
        refl.move_to([3.4, 0.0, 0])
        prev_arrow = Arrow(dec.get_right(), refl.get_left(), buff=0.1, color=DOC, stroke_width=5)
        prev_lab = Mono("Previous analysis:", 26, DOC).next_to(prev_arrow, UP, buff=0.18)
        deep = Mono("deep_analysis", 36, GRAPH).move_to([0, 1.4, 0])
        brace_line = Line([-5.6, 0.8, 0], [5.6, 0.8, 0], color=GRAPH, stroke_width=2)

        ans = [mchip(f"answer {x}", DOC, 28) for x in "ABC"]
        pos0 = [[-4.2, 0.8, 0], [0.9, -0.9, 0], [4.3, 0.9, 0]]
        for c, p in zip(ans, pos0):
            c.move_to(p)

        def active(i):
            return [labels[k].animate.set_color(HILITE if k == i else MUTED) for k in range(3)]

        with self.beat("b04", tail=0.3) as b:
            stage0 = VGroup(agent, alab, term, stream, stream_lab, rpan, rtitle, nollm, kw, rrow)
            b.play(FadeOut(stage0), run_time=0.5)
            b.play(LaggedStart(*[FadeIn(l, shift=DOWN * 0.2) for l in labels], lag_ratio=0.3), run_time=1.0)
            b.wait_until("chain")
            b.play(*active(0), FadeIn(dec, shift=RIGHT * 0.3), FadeIn(refl, shift=LEFT * 0.3), run_time=0.7)
            b.wait(b.until_word("pipes"))
            b.play(Create(prev_arrow), run_time=0.6)
            b.wait(b.until_word("previous"))
            b.play(FadeIn(prev_lab, shift=DOWN * 0.15), run_time=0.6)
            b.wait_until("circuit")
            long_arrow = Arrow([-2.55, 0.0, 0], [2.55, 0.0, 0], buff=0, color=GRAPH, stroke_width=5)
            b.play(*active(1), FadeOut(prev_arrow), FadeOut(prev_lab), dec.animate.move_to([-4.2, 0.0, 0]),
                   refl.animate.move_to([4.2, 0.0, 0]), run_time=0.8)
            long_arrow = Arrow(dec.get_right(), refl.get_left(), buff=0.1, color=GRAPH, stroke_width=5)
            b.play(Create(long_arrow), FadeIn(deep, shift=DOWN * 0.2), run_time=0.7)
            b.wait(b.until_word("decomposed,"))
            b.play(Indicate(dec.lab, color=HILITE), run_time=0.6)
            b.wait(b.until_word("chain", 2))
            cot.move_to([0, 0.0, 0])
            a_l = Arrow(dec.get_right(), cot.get_left(), buff=0.1, color=GRAPH, stroke_width=5)
            a_r = Arrow(cot.get_right(), refl.get_left(), buff=0.1, color=GRAPH, stroke_width=5)
            b.play(FadeOut(long_arrow), FadeIn(cot, scale=0.8), Create(a_l), Create(a_r), run_time=0.7)
            b.wait(b.until_word("reflection."))
            b.play(Indicate(refl.lab, color=HILITE), run_time=0.6)
            b.wait_until("ens")
            stage1 = VGroup(dec, cot, refl, a_l, a_r, deep)
            b.play(*active(2), FadeOut(stage1), run_time=0.5)
            b.play(LaggedStart(*[FadeIn(c, scale=0.8) for c in ans], lag_ratio=0.3), run_time=1.0)
            b.wait(b.until_word("clustering"))
            ring = Ellipse(width=6.6, height=1.9, stroke_color=PROJ, stroke_width=3).move_to([0, 0.25, 0])
            b.play(ans[0].animate.move_to([-1.6, 0.25, 0]), ans[1].animate.move_to([1.6, 0.25, 0]),
                   ans[2].animate.move_to([5.0, -1.5, 0]), Create(ring), run_time=1.2)
            sim = T("similarity 0.85", 32, MUTED).move_to([0, -1.15, 0])
            vote = T("vote  2 of 3", 44, PROJ).move_to([0, 1.7, 0])
            b.wait(b.until_word("embedding"))
            b.play(FadeIn(sim, shift=UP * 0.15), FadeIn(vote, shift=DOWN * 0.15), run_time=0.6)
            b.wait(max(0.0, b.remaining() - 0.55))
            b.play(FadeOut(*self.mobjects), run_time=0.5)

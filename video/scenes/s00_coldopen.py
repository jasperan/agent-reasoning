import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *
from scenes._shared import *


def at(b, t):
    """Hold until absolute beat offset t (seconds from beat start)."""
    d = t - b.elapsed()
    if d > 0.03:
        b.wait(d)


class S00_ColdOpen(NarratedScene):
    def construct(self):
        # ------------------------------------------------------------------ b01: riddle + name
        with self.beat("b01") as b:
            jug3 = Rectangle(width=2.3, height=2.04, stroke_color=DOC, stroke_width=4)
            jug5 = Rectangle(width=2.3, height=3.4, stroke_color=DOC, stroke_width=4)
            jug3.move_to([-3.0, -0.6 + 1.02, 0])
            jug5.move_to([3.0, -0.6 + 1.7, 0])
            l3 = T("3 gal", HEADING, INK).move_to(jug3)
            l5 = T("5 gal", HEADING, INK).move_to(jug5)
            goal_y = -0.6 + 2.72
            goal_line = DashedLine([1.0, goal_y, 0], [4.15, goal_y, 0], color=HILITE, stroke_width=3)
            goal = T("4 gal?", HEADING, HILITE).move_to([0.0, goal_y, 0])

            name = model_name("gemma3:270m", "tot", 52).move_to([0, -1.9, 0])

            b.play(Create(jug3), Create(jug5), run_time=1.6)
            b.play(Indicate(jug3, color=HILITE), run_time=0.7)
            at(b, 2.4)
            b.play(FadeIn(l3, shift=UP * 0.2), run_time=0.5)
            at(b, 3.0)
            b.play(Indicate(jug3, color=HILITE), run_time=0.6)
            at(b, 3.7)
            b.play(FadeIn(l5, shift=UP * 0.2), run_time=0.5)
            at(b, 4.4)
            b.play(Indicate(jug5, color=HILITE), run_time=0.7)
            at(b, 5.4)
            b.play(Indicate(jug3, color=HILITE), Indicate(jug5, color=HILITE), run_time=0.8)
            at(b, 6.6)
            b.play(Create(goal_line), Write(goal), run_time=0.9)
            b.wait_until("name")
            b.play(FadeIn(name.base, shift=UP * 0.2), run_time=0.8)
            b.wait_until("plus")
            b.play(Write(name.plus), Write(name.tag), run_time=0.9)
            b.play(Indicate(name.tag, color=HILITE), run_time=0.8)

        # ------------------------------------------------------------------ b02: mini tree
        with self.beat("b02") as b:
            parts = VGroup(name.base, name.plus, name.tag)
            root = thought_node("query", 0.8, ROW, font_size=30).move_to([0, 1.5, 0])
            lnode = thought_node("", 0.5, GRAPH).move_to([-3.4, -0.6, 0])
            rnode = thought_node("", 0.5, GRAPH).move_to([3.4, -0.6, 0])
            ledge, redge = connect(root, lnode), connect(root, rnode)
            lpill = call_pill("call", 28).move_to(ledge.get_center())
            rpill = call_pill("call", 28).move_to(redge.get_center())
            lscore = T("0.0", HEADING, INK).move_to([-3.4, -1.65, 0])
            rscore = T("1.0", HEADING, INK).move_to([3.4, -1.65, 0])
            ans_arrow = Arrow([3.4, -2.05, 0], [3.4, -2.45, 0], buff=0, color=PROJ, stroke_width=4,
                              max_tip_length_to_length_ratio=0.5)
            ans = Chip("answer", PROJ, filled=True, font_size=30).move_to([3.4, -2.95, 0])

            b.play(FadeOut(VGroup(jug3, jug5, l3, l5, goal_line, goal), shift=DOWN * 0.2),
                   parts.animate.scale(0.75).move_to([0, 3.0, 0]), run_time=1.0)
            b.play(FadeIn(root, scale=0.8), run_time=0.6)
            b.play(Create(ledge), Create(redge), FadeIn(lnode), FadeIn(rnode), run_time=0.8)
            b.play(FadeIn(lpill, scale=0.8), FadeIn(rpill, scale=0.8), run_time=0.5)
            at(b, 2.1)
            b.play(Indicate(lpill, color=HILITE), Indicate(rpill, color=HILITE), run_time=0.7)
            at(b, 4.0)
            b.play(Indicate(lnode.circle, color=HILITE), Indicate(rnode.circle, color=HILITE), run_time=0.6)
            b.wait_until("score")
            b.play(FadeIn(lscore, shift=UP * 0.2), FadeIn(rscore, shift=UP * 0.2), run_time=0.6)
            b.wait_until("prune")
            b.play(
                lnode.circle.animate.set_stroke(color=HOT, opacity=0.25).set_fill(opacity=0.25),
                ledge.animate.set_color(HOT).set_opacity(0.25),
                lpill.animate.fade_to(0.25),
                lscore.animate.set_color(HOT).set_opacity(0.25),
                rnode.circle.animate.set_stroke(color=HILITE),
                root.circle.animate.set_stroke(color=HILITE),
                redge.animate.set_color(HILITE),
                rscore.animate.set_color(HILITE),
                run_time=0.9)
            at(b, 7.1)
            b.play(GrowArrow(ans_arrow), FadeIn(ans, shift=UP * 0.2), run_time=0.7)

        # ------------------------------------------------------------------ b03: layer + quote
        with self.beat("b03") as b:
            tree = VGroup(root, lnode, rnode, ledge, redge, lpill, rpill, lscore, rscore, ans_arrow, ans)
            layer_cap = Chip("a thin layer around the same model", GRAPH, filled=False, font_size=32)
            layer_cap.move_to([0, 3.0, 0])
            dots = VGroup(*[Dot([-1.65 + 1.1 * c, 1.65 - 1.1 * r, 0], radius=0.2, color=GRAPH)
                            for r in range(4) for c in range(4)])
            dots.move_to([0, -0.3, 0])
            layer = RoundedRectangle(corner_radius=0.3, width=4.9, height=4.9, stroke_color=GRAPH,
                                     stroke_width=2.5).move_to(dots)
            links = VGroup()
            for r in range(4):
                for c in range(4):
                    i = r * 4 + c
                    if c < 3:
                        links.add(Line(dots[i], dots[i + 1], color=GRAPH, stroke_width=2))
                    if r < 3:
                        links.add(Line(dots[i], dots[i + 4], color=GRAPH, stroke_width=2))
            links.set_z_index(-1)
            q1 = T("From predicting the next token,", 54, INK, slant=ITALIC).move_to([0, 0.7, 0])
            q2 = T("to predicting the next thought.", 54, HILITE, slant=ITALIC).move_to([0, -0.3, 0])
            cap = T("README", BODY, MUTED).move_to([0, -1.5, 0])

            b.play(FadeOut(VGroup(tree, parts), shift=DOWN * 0.2), run_time=0.8)
            b.play(Write(layer_cap), run_time=1.2)
            at(b, 2.3)
            b.play(Create(layer), run_time=1.4)
            at(b, 4.0)
            b.play(LaggedStart(*[FadeIn(d, scale=0.3) for d in dots], lag_ratio=0.08), run_time=1.6)
            at(b, 7.1)
            b.play(Create(links), run_time=1.6)
            b.wait_until("quote")
            b.play(FadeOut(VGroup(layer_cap, dots, layer, links)), run_time=0.5)
            b.play(Write(q1), run_time=1.5)
            at(b, 11.3)
            b.play(Write(q2), FadeIn(cap, shift=UP * 0.15), run_time=1.2)

        # ------------------------------------------------------------------ b04: promise + title
        with self.beat("b04") as b:
            c1 = Chip("how it works", ROW, font_size=30)
            c2 = Chip("when it pays", PROJ, font_size=30)
            c3 = Chip("what it costs", HOT, font_size=30)
            row = VGroup(c1, c2, c3).arrange(RIGHT, buff=0.6).move_to([0, 0.2, 0])
            title = T("Agent Reasoning", TITLE, INK).move_to([0, 0.5, 0])
            sub = T("The Thinking Layer", HEADING, PROJ).next_to(title, DOWN, buff=0.35)
            rule = Line(LEFT, RIGHT, color=PROJ, stroke_width=4).set_width(title.width + 0.6)
            rule.next_to(sub, DOWN, buff=0.3)

            b.play(FadeOut(VGroup(q1, q2, cap), shift=DOWN * 0.2), run_time=0.6)
            at(b, 0.9)
            b.play(FadeIn(c1, shift=RIGHT * 0.3), run_time=0.6)
            at(b, 1.7)
            b.play(Indicate(c1.label, color=HILITE), run_time=0.7)
            at(b, 3.1)
            b.play(FadeIn(c2, shift=RIGHT * 0.3), run_time=0.6)
            at(b, 3.9)
            b.play(Indicate(c2.label, color=HILITE), run_time=0.7)
            at(b, 4.9)
            b.play(FadeIn(c3, shift=RIGHT * 0.3), run_time=0.6)
            at(b, 5.7)
            b.play(Indicate(c3.label, color=HILITE), run_time=0.7)
            b.wait_until("title")
            b.play(FadeOut(row), run_time=0.4)
            b.play(Write(title), run_time=1.0)
            at(b, 8.0)
            b.play(Write(sub), Create(rule), run_time=0.8)
        self.silence(2.3)
        self.play(FadeOut(*self.mobjects), run_time=0.8)

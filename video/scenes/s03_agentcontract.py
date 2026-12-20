import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *
from scenes._shared import *


def at(b, t):
    """Hold until t seconds after the beat start."""
    b.wait(max(0.0, t - b.elapsed()))


def pattern_line():
    dots = [call_dot(0.6, 0.34).move_to([-1.2 + 0.8 * i, 0, 0]) for i in range(4)]
    arrows = [Arrow(dots[i].get_right(), dots[i + 1].get_left(), buff=0.05, stroke_width=3,
                    max_tip_length_to_length_ratio=0.5, color=GRAPH) for i in range(3)]
    return VGroup(*dots, *arrows)


def pattern_tree():
    pts = [(0, 0.8), (-0.9, 0.0), (0.9, 0.0), (-1.35, -0.8), (-0.45, -0.8), (0.45, -0.8), (1.35, -0.8)]
    edges = [(0, 1), (0, 2), (1, 3), (1, 4), (2, 5), (2, 6)]
    dots = [call_dot(0.5, 0.3).move_to([x, y, 0]) for x, y in pts]
    lines = [Line(dots[a].get_center(), dots[b].get_center(), color=GRAPH, stroke_width=3).set_z_index(-1)
             for a, b in edges]
    return VGroup(*dots, *lines)


def pattern_loop():
    dots = [call_dot(0.6, 0.34).move_to([-0.95 + 0.95 * i, 0.35, 0]) for i in range(3)]
    arrows = [Arrow(dots[i].get_right(), dots[i + 1].get_left(), buff=0.05, stroke_width=3,
                    max_tip_length_to_length_ratio=0.5, color=GRAPH) for i in range(2)]
    back = CurvedArrow(dots[2].get_bottom() + DOWN * 0.05, dots[0].get_bottom() + DOWN * 0.05,
                       angle=TAU / 4, color=GRAPH, stroke_width=3, tip_length=0.2)
    return VGroup(*dots, *arrows, back)


class S03_AgentContract(NarratedScene):
    def construct(self):
        header = SectionHeader("Part 1 · The plumbing", "BaseAgent")

        # ------------------------------------------------------------ b01
        with self.beat("b01") as b:
            box = RoundedRectangle(corner_radius=0.25, width=5.6, height=3.4, stroke_color=GRAPH,
                                   stroke_width=4, fill_color=PANEL, fill_opacity=1)
            box_label = T("BaseAgent", TITLE, GRAPH).move_to(box.get_top() + DOWN * 0.65)
            inner = RoundedRectangle(corner_radius=0.18, width=4.0, height=1.1, stroke_color=ROW,
                                     stroke_width=3, fill_color=ROW, fill_opacity=0.1)
            inner_label = Mono("OllamaClient", BODY, ROW).move_to(inner)
            inner_g = VGroup(inner, inner_label).move_to(box.get_center() + DOWN * 0.55)
            agent = VGroup(box, box_label, inner_g).move_to([0, 0.0, 0])
            b.play(FadeIn(header, shift=DOWN * 0.2), Create(box), Write(box_label), run_time=1.2)
            at(b, 2.5)
            b.play(FadeIn(inner_g, shift=UP * 0.2, scale=0.9), run_time=0.8)
            at(b, 3.8)
            b.play(Indicate(inner_label, color=HILITE), run_time=0.8)
            at(b, 5.5)
            b.play(Indicate(box_label, color=HILITE), run_time=0.8)
            b.wait_until("stream")
            b.play(agent.animate.shift(LEFT * 3.0), run_time=0.7)
            sig = Mono("stream(query)", BODY + 4, HILITE).next_to(box, DOWN, buff=0.4)
            b.play(Write(sig), run_time=0.6)
            out = Arrow(box.get_right() + RIGHT * 0.05, [0.2, box.get_center()[1], 0], buff=0, color=HILITE,
                        stroke_width=4)
            b.play(GrowArrow(out), run_time=0.4)
            chips = VGroup(*[Chip(t, DOC, filled=False, font_size=LABEL) for t in
                             ["The", "meaning", "of", "life"]]).arrange(RIGHT, buff=0.2)
            chips.next_to(out, RIGHT, buff=0.25)
            b.play(LaggedStart(*[FadeIn(c, shift=RIGHT * 0.4) for c in chips], lag_ratio=0.45), run_time=1.3)

        # ------------------------------------------------------------ b02
        with self.beat("b02") as b:
            lines = ["{",
                     '  "model": "gemma3:270m",',
                     '  "prompt": "...",',
                     '  "stream": true,',
                     '  "temperature": 0.7,',
                     '  "top_k": 40,',
                     '  "top_p": 0.9,',
                     '  "num_predict": 2048',
                     "}"]
            code = CodeBlock(lines, "json", font_size=22, title="POST /api/generate").move_to([3.5, 0.0, 0])
            for i in range(1, 8):
                code.line(i).set_opacity(0)
            small = agent.copy().scale(0.8).move_to([-4.2, 0.0, 0])
            link = Arrow([-1.9, 0.0, 0], [code.get_left()[0] - 0.1, 0.0, 0], buff=0, color=GRAPH, stroke_width=3)
            b.play(FadeOut(VGroup(chips, out, sig)), Transform(agent, small), run_time=0.8)
            b.play(FadeIn(code), GrowArrow(link), run_time=0.7)
            for i, t in [(1, 1.0), (2, 2.0), (3, 3.1), (4, 4.6), (5, 7.0), (6, 7.8)]:
                at(b, t)
                b.play(code.line(i).animate.set_opacity(1), run_time=0.5)
            at(b, 9.2)
            hl = code.highlight(7)
            hl.set_z_index(1)
            b.play(code.line(7).animate.set_opacity(1), FadeIn(hl), run_time=0.6)
            b.play(Indicate(code.line(7), color=HILITE), run_time=0.8)

        # ------------------------------------------------------------ b03
        with self.beat("b03") as b:
            pill = call_pill("one call", BODY).move_to([0, 0.9, 0])
            meter = CallMeter("LLM calls").move_to([0, -0.5, 0])
            b.play(FadeOut(VGroup(agent, code, link, hl)), run_time=0.6)
            b.play(FadeIn(pill, scale=0.7), FadeIn(meter), run_time=0.8)
            at(b, 1.8)
            b.play(meter.set_to(1, 0.8))
            at(b, 2.9)
            b.play(Indicate(meter.number, color=HILITE, scale_factor=1.3), run_time=0.7)
            at(b, 3.6)
            b.play(Indicate(pill.label, color=HILITE, scale_factor=1.15), run_time=0.6)
            b.wait_until("calls")
            b.play(Indicate(pill, color=HILITE, scale_factor=1.15), run_time=0.9)
            b.wait_until("shapes")
            row = VGroup(pattern_line().scale(1.4).move_to([-4.4, 0.4, 0]),
                         pattern_tree().scale(1.4).move_to([0, 0.4, 0]),
                         pattern_loop().scale(1.4).move_to([4.5, 0.4, 0]))
            b.play(FadeOut(VGroup(pill, meter)), run_time=0.4)
            b.play(LaggedStart(*[FadeIn(p) for p in row], lag_ratio=0.5), run_time=2.0)
            cap = T("order, count, visibility", HEADING - 6, MUTED).move_to([0, -1.9, 0])
            b.play(FadeIn(cap, shift=UP * 0.2), run_time=0.7)

        # ------------------------------------------------------------ b04
        with self.beat("b04") as b:
            C, R = np.array([-3.6, 0.1, 0]), 1.75
            ring = Circle(radius=R, color=GRAPH, stroke_width=3).move_to(C).set_z_index(-1)
            pills = []
            for k in range(6):
                ang = 90 * DEGREES - 60 * DEGREES * k
                p = Chip(str(k + 1), HOT if k == 5 else DOC, filled=True, font_size=LABEL)
                p.move_to(C + R * np.array([np.cos(ang), np.sin(ang), 0])).fade_to(0.25)
                pills.append(p)
            meter = CallMeter("LLM calls", cap=5).move_to([3.0, 1.3, 0])
            cap_lbl = T("cap 5", LABEL, MUTED).next_to(meter, DOWN, buff=0.25)
            b.play(FadeOut(row), FadeOut(cap), Create(ring), FadeIn(VGroup(*pills)), FadeIn(meter),
                   FadeIn(cap_lbl), run_time=0.6)
            b.play(LaggedStart(*[p.animate.fade_to(1.0) for p in pills[:5]], lag_ratio=0.8),
                   meter.tracker.animate(rate_func=linear).set_value(5), run_time=1.4)
            b.wait_until("budget")
            msg = Mono("[Budget exceeded: 6/5 LLM calls]", 24, HOT).move_to([3.0, -0.4, 0])
            b.play(pills[5].animate.fade_to(1.0), meter.set_to(6, 0.5), run_time=0.5)
            b.play(FadeIn(msg, shift=UP * 0.2), Indicate(pills[5], color=HILITE), run_time=0.7)
            at(b, 4.6)
            b.play(Indicate(msg, color=HILITE), run_time=0.8)
            at(b, 6.3)
            b.play(Indicate(cap_lbl, color=HILITE), run_time=0.8)
            b.wait_until("pause")
            b.play(FadeOut(VGroup(meter, cap_lbl, msg)), run_time=0.5)
            ang = 90 * DEGREES - 60 * DEGREES * 2.5
            pos = C + R * np.array([np.cos(ang), np.sin(ang), 0])
            pause = VGroup(Circle(radius=0.34, stroke_width=0, fill_color=BG, fill_opacity=1),
                           Rectangle(width=0.12, height=0.46, stroke_width=0, fill_color=GRAPH, fill_opacity=1)
                           .shift(LEFT * 0.1),
                           Rectangle(width=0.12, height=0.46, stroke_width=0, fill_color=GRAPH, fill_opacity=1)
                           .shift(RIGHT * 0.1)).move_to(pos).set_z_index(2)
            dbg = Mono("_debug_event.wait()", 28, GRAPH).move_to([3.3, pos[1], 0])
            tie = Arrow(dbg.get_left() + LEFT * 0.15, pos + RIGHT * 0.5, buff=0, color=GRAPH, stroke_width=3)
            b.play(FadeIn(pause, scale=1.6), run_time=0.5)
            b.play(FadeIn(dbg, shift=LEFT * 0.2), GrowArrow(tie), run_time=0.6)
            b.play(Indicate(dbg, color=HILITE), run_time=0.8)
            b.wait(max(0.0, b.remaining() - 0.7))
            b.play(FadeOut(*self.mobjects), run_time=0.6)

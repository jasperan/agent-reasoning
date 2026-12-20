import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *
from scenes._shared import *

FS = 28          # prompt font size
PITCH = 0.52     # prompt line pitch
PAD = 0.25


def at(b, t):
    b.wait(max(0.0, t - b.elapsed()))


def row_y(row):
    """Local y of a prompt row centre, panel top-left at the origin."""
    return -PAD - PITCH / 2 - PITCH * row


def prompt_line(s, row, color=INK):
    m = Mono(s, FS, color)
    m.move_to([0.4, row_y(row), 0], aligned_edge=LEFT)
    return m


def panel_rect(width, rows):
    h = rows * PITCH + 2 * PAD
    r = RoundedRectangle(corner_radius=0.15, width=width, height=h, stroke_color=DOC, stroke_width=3,
                         fill_color=PANEL, fill_opacity=1)
    r.move_to([width / 2, -h / 2, 0])
    return r


class S04_ChainOfThought(NarratedScene):
    def construct(self):
        play_chapter_card(self, "Part 2", "Sixteen ways to think")
        header = SectionHeader("Part 2 · Lines", "Standard, Chain of Thought")

        # ---- prompt geometry (all in local coordinates, top-left of the panel at the origin)
        q = prompt_line("Question: {query}", 0)
        ans = prompt_line("Answer:", 2)
        cot_lines = ["Think step-by-step.", "Number each step (Step 1, Step 2, ...).",
                     "Provide a detailed final answer."]
        cot = [prompt_line(s, 2 + i, HILITE) for i, s in enumerate(cot_lines)]
        w_s = q.get_right()[0] + 0.4
        w_c = max(m.get_right()[0] for m in cot) + 0.4
        rect_s, rect_c = panel_rect(w_s, 3), panel_rect(w_c, 6)
        prompt = VGroup(rect_s, q, ans)
        prompt.shift(RIGHT * (-w_s / 2) + UP * (0.3 + rect_s.height / 2))      # centred at (0, 0.3)
        label = T("standard agent", LABEL + 2, MUTED).next_to(rect_s, UP, buff=0.25)
        meter = CallMeter("LLM calls").move_to([4.4, -2.9, 0])

        # ------------------------------------------------------------ b01
        with self.beat("b01") as b:
            b.play(FadeIn(header, shift=DOWN * 0.2), FadeIn(label, shift=DOWN * 0.2), Create(rect_s),
                   run_time=0.9)
            b.play(Write(q), run_time=1.0)
            at(b, 2.9)
            b.play(Indicate(q, color=HILITE), run_time=0.7)
            at(b, 3.9)
            b.play(Write(ans), run_time=0.7)
            b.wait_until("one")
            pr = VGroup(prompt, label)
            b.play(pr.animate.shift(LEFT * (4.3 + 0.0)), run_time=0.7)
            pill = call_pill("call", LABEL).move_to([-0.2, rect_s.get_center()[1], 0])
            a1 = Arrow([rect_s.get_right()[0] + 0.1, pill.get_center()[1], 0], pill.get_left() + LEFT * 0.1,
                       buff=0, color=GRAPH, stroke_width=3)
            b.play(GrowArrow(a1), FadeIn(pill, shift=RIGHT * 0.3), FadeIn(meter), run_time=0.5)
            out = Chip("answer", PROJ, filled=False, font_size=LABEL).move_to([3.3, pill.get_center()[1], 0])
            a2 = Arrow(pill.get_right() + RIGHT * 0.1, out.get_left() + LEFT * 0.1, buff=0, color=GRAPH,
                       stroke_width=3)
            b.play(GrowArrow(a2), FadeIn(out, shift=RIGHT * 0.3), meter.set_to(1, 0.5), run_time=0.6)
            b.play(Indicate(out.label, color=HILITE), run_time=0.7)

        # ------------------------------------------------------------ b02
        with self.beat("b02") as b:
            left = -w_c / 2
            top = 1.9
            dx = left - rect_s.get_corner(UL)[0] + 0.0
            dy = top - rect_s.get_corner(UL)[1]
            # after the shift the standard panel (TL at `left`,`top`) is the local origin shifted
            tl = np.array([left, top, 0])
            b.play(FadeOut(VGroup(pill, a1, a2, out)), pr.animate.shift(np.array([dx, dy, 0])), run_time=0.9)
            chip = Chip("Chain of Thought", ROW, filled=False, font_size=BODY).move_to([0, top + 0.5, 0])
            at(b, 1.2)
            b.play(FadeOut(label), run_time=0.3)
            b.play(FadeIn(chip, shift=DOWN * 0.2), run_time=0.5)
            b.wait_until("inject")
            new_rect = rect_c.copy().shift(tl)
            b.play(Transform(rect_s, new_rect), ans.animate.shift(DOWN * 3 * PITCH), run_time=0.8)
            for m in cot:
                m.shift(tl)
            for m, t in zip(cot, [3.7, 4.9, 6.1]):
                at(b, t)
                b.play(Write(m), run_time=1.0)
            b.wait_until("still")
            b.play(Indicate(meter, color=HILITE, scale_factor=1.25), run_time=0.9)

        # ------------------------------------------------------------ b03
        with self.beat("b03") as b:
            prompt_chip = Chip("prompt", DOC, filled=False, font_size=LABEL).move_to([-5.3, 1.4, 0])
            pill = call_pill("call", LABEL).move_to([-3.1, 1.4, 0])
            e1 = Arrow(prompt_chip.get_right() + RIGHT * 0.05, pill.get_left() + LEFT * 0.05, buff=0,
                       color=GRAPH, stroke_width=3)
            e2 = Arrow(pill.get_right() + RIGHT * 0.05, [-1.75, 1.4, 0], buff=0, color=GRAPH, stroke_width=3)
            old = VGroup(prompt, chip, *cot)
            b.play(FadeOut(old, shift=LEFT * 0.5), FadeIn(prompt_chip, shift=RIGHT * 0.3), run_time=0.7)
            b.play(GrowArrow(e1), FadeIn(pill), GrowArrow(e2), run_time=0.5)
            steps = [Mono(f"Step {i}: ...", 34, INK) for i in (1, 2, 3)]
            for i, s in enumerate(steps):
                s.move_to([-1.5, 2.2 - 0.8 * i, 0], aligned_edge=LEFT)
            at(b, 1.0)
            b.play(Write(steps[0]), run_time=0.8)
            at(b, 1.9)
            b.play(Write(steps[1]), run_time=0.8)
            b.wait_until("regex")

            def scan_box(s):
                return RoundedRectangle(corner_radius=0.1, width=s.width + 0.4, height=0.7, stroke_color=GRAPH,
                                        stroke_width=4).move_to(s)
            scanner = scan_box(steps[0])
            b.play(Create(scanner), run_time=0.4)
            b.play(scanner.animate.become(scan_box(steps[1])), run_time=0.6)
            pat = Mono(r"Step\s*(\d+)", 34, HILITE).move_to([0.2, -0.4, 0])
            b.play(FadeIn(pat, shift=UP * 0.2), run_time=0.6)
            at(b, 5.3)
            b.play(Indicate(pat[0:4], color=GRAPH), run_time=0.7)
            at(b, 6.0)
            b.play(Indicate(pat[8:11], color=GRAPH), run_time=0.7)

            nodes = [thought_node(str(i), 0.45, ROW, font_size=BODY) for i in (1, 2, 3)]
            for i, n in enumerate(nodes):
                n.move_to([-1.0 + 1.6 * i, -1.6, 0])
            edges = [connect(nodes[0], nodes[1]), connect(nodes[1], nodes[2])]
            ev = T("chain_step event", BODY - 2, MUTED).move_to([4.9, -1.6, 0])
            b.wait_until("new")
            b.play(scanner.animate.become(scan_box(steps[0])), FadeIn(nodes[0], scale=0.5), run_time=0.5)
            b.play(Indicate(steps[0], color=HILITE), run_time=0.4)
            at(b, 7.9)
            b.play(scanner.animate.become(scan_box(steps[1])), FadeIn(nodes[1], scale=0.5), Create(edges[0]),
                   run_time=0.5)
            b.play(Indicate(steps[1], color=HILITE), run_time=0.4)
            at(b, 8.8)
            b.play(Write(steps[2]), scanner.animate.become(scan_box(steps[2])), FadeIn(nodes[2], scale=0.5),
                   Create(edges[1]), run_time=0.8)
            b.play(FadeIn(ev, shift=LEFT * 0.2), run_time=0.6)

        # ------------------------------------------------------------ b04
        with self.beat("b04") as b:
            b.play(FadeOut(VGroup(*steps, pat, scanner, prompt_chip, pill, e1, e2, ev, meter)), run_time=0.6)
            final = thought_node("final", 0.5, PROJ)
            final.move_to([-1.0 + 1.6 * 3 + 0.2, -1.6, 0])
            ce = connect(nodes[2], final)
            chain = VGroup(*nodes, *edges, final, ce)
            b.play(FadeIn(final, scale=0.5), Create(ce), run_time=0.5)
            b.play(chain.animate.scale(1.6).move_to([0, 0.5, 0]), run_time=1.2)
            for t, n in [(3.0, nodes[0]), (3.8, nodes[1]), (4.6, nodes[2]), (5.6, final)]:
                at(b, t)
                b.play(Indicate(n, color=HILITE), run_time=0.7)
            m = motto("A chain is a prompt, plus a parser.")
            m.move_to([0, -2.0, 0])
            b.wait_until("motto")
            b.play(Write(m), run_time=1.2)
            b.wait(max(0.0, b.remaining() - 0.7))
            b.play(FadeOut(*self.mobjects), run_time=0.6)

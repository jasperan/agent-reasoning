import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *
from scenes._shared import *


def at(b, t):
    """Hold until absolute beat offset t (seconds from beat start)."""
    d = t - b.elapsed()
    if d > 0.03:
        b.wait(d)


def labelled_box(width, color, height=2.0):
    return RoundedRectangle(corner_radius=0.2, width=width, height=height, stroke_color=color,
                            stroke_width=4, fill_color=PANEL, fill_opacity=1.0)


def path_chip(text, color=MUTED):
    label = Mono(text, 26, color)
    box = RoundedRectangle(corner_radius=0.25, width=label.width + 0.5, height=0.6,
                           stroke_color=color, stroke_width=2.5, fill_color=color, fill_opacity=0.08)
    label.move_to(box)
    return VGroup(box, label)


class S01_TheMap(NarratedScene):
    def construct(self):
        # ------------------------------------------------------------------ b01: the sentence
        with self.beat("b01") as b:
            head = T("The idea in one sentence", HEADING, INK).move_to([0, 2.8, 0])

            box1 = labelled_box(4.6, ROW).move_to([-3.8, 0.3, 0])
            name = model_name("gemma3:270m", "cot", 28)
            name.scale_to_fit_width(4.2).move_to(box1)
            box2 = labelled_box(2.2, GRAPH).move_to([0.4, 0.3, 0])
            lab2 = T("agent", HEADING, INK).move_to(box2)
            box3 = labelled_box(3.8, DOC).move_to([4.2, 0.3, 0])
            lab3 = T("Ollama", HEADING, INK).move_to(box3).shift(LEFT * 0.6)
            loop = shape_icon("loop", color_a=DOC, color_b=DOC, scale=0.7).move_to(box3).shift(RIGHT * 1.3)
            arr1 = Arrow([-1.5, 0.3, 0], [-0.7, 0.3, 0], buff=0, color=MUTED, stroke_width=5)
            arr2 = Arrow([1.5, 0.3, 0], [2.3, 0.3, 0], buff=0, color=MUTED, stroke_width=5)
            pipeline = VGroup(box1, name, arr1, box2, lab2, arr2, box3, lab3, loop)

            b.play(Write(head), run_time=1.3)
            b.wait_until("model")
            b.play(FadeIn(box1, shift=RIGHT * 0.3), FadeIn(name, shift=RIGHT * 0.3), run_time=0.7)
            b.play(Indicate(name.tag, color=HILITE), run_time=0.7)
            b.wait_until("agent")
            b.play(GrowArrow(arr1), FadeIn(box2, shift=RIGHT * 0.3), FadeIn(lab2, shift=RIGHT * 0.3), run_time=0.7)
            b.wait_until("loop")
            b.play(GrowArrow(arr2), FadeIn(box3, shift=RIGHT * 0.3), FadeIn(lab3, shift=RIGHT * 0.3),
                   FadeIn(loop), run_time=0.7)
            b.play(Rotate(loop, angle=-TAU, about_point=loop.get_center(), rate_func=smooth),
                   run_time=min(1.5, max(0.3, b.remaining())))

        # ------------------------------------------------------------------ b02: agenda
        with self.beat("b02") as b:
            rows = []
            for n, (txt, col) in enumerate([("The plumbing", GRAPH), ("Sixteen strategies", DOC),
                                            ("Putting them to work", PROJ), ("The numbers", HILITE)], 1):
                rows.append(Chip(f"{n}   {txt}", col, font_size=36))
            agenda = VGroup(*rows).arrange(DOWN, aligned_edge=LEFT, buff=0.15).move_to([0, -0.5, 0])

            b.play(FadeOut(head, shift=UP * 0.2),
                   pipeline.animate.scale(0.85).move_to([0, 2.65, 0]), run_time=1.2)
            for key, c in zip(["p1", "p2", "p3", "p4"], rows):
                b.wait_until(key)
                b.play(FadeIn(c, shift=RIGHT * 0.4), run_time=0.6)
                b.play(Indicate(c.label, color=HILITE), run_time=0.7)

        # ------------------------------------------------------------------ b03: five shapes
        with self.beat("b03") as b:
            cap = T("sixteen strategies, five shapes", HEADING, INK).move_to([0, 2.4, 0])
            xs = [-5.3, -2.65, 0.0, 2.65, 5.3]
            names = ["line", "tree", "loop", "conversation", "tool"]
            icons = [shape_icon(k, scale=1.5).move_to([x, 0.4, 0]) for k, x in zip(SHAPE_NAMES, xs)]
            labels = [T(n, LABEL + 2, INK).move_to([x, -1.2, 0]) for n, x in zip(names, xs)]

            b.play(FadeOut(VGroup(*rows, pipeline), shift=DOWN * 0.2), run_time=0.8)
            b.play(Write(cap), run_time=1.4)
            for key, ic, lb in zip(["line", "tree", "loop", "talk", "tool"], icons, labels):
                b.wait_until(key)
                b.play(FadeIn(ic, scale=0.6), FadeIn(lb, shift=UP * 0.15), run_time=0.5)

        # ------------------------------------------------------------------ b04: sources
        with self.beat("b04") as b:
            root = Chip("the repository", ROW, font_size=34).move_to([-4.7, 0.5, 0])
            specs = [("src/agent_reasoning/agents/", 2.9), ("README.md", 3.6), ("benchmarks/", 4.8),
                     ("arena_report.md", 5.2), ("benchmark_output.txt", 5.6)]
            chips, lines = [], []
            for i, (txt, _) in enumerate(specs):
                pc = path_chip(txt)
                pc.move_to([0, 2.2 - 0.85 * i, 0]).align_to([-2.4, 0, 0], LEFT)
                chips.append(pc)
                ln = Line(root.box.get_right(), pc[0].get_left(), color=GRAPH, stroke_width=2)
                ln.set_z_index(-1)
                lines.append(ln)
            slabel = T("disagree? we say so", 40, HILITE, weight=BOLD)
            sbox = RoundedRectangle(corner_radius=0.1, width=slabel.width + 0.7, height=slabel.height + 0.6,
                                    stroke_color=HILITE, stroke_width=6).move_to(slabel)
            stamp = VGroup(sbox, slabel).rotate(-6 * DEGREES).move_to([0, -2.7, 0])
            stamp.label = slabel

            b.play(FadeOut(VGroup(cap, *icons, *labels), shift=DOWN * 0.2), run_time=0.7)
            b.play(FadeIn(root, shift=RIGHT * 0.3), run_time=0.7)
            for (txt, t), pc, ln in zip(specs, chips, lines):
                at(b, t)
                b.play(Create(ln), FadeIn(pc, shift=RIGHT * 0.3), run_time=0.45)
            b.wait_until("sources")
            b.play(FadeIn(stamp, scale=1.3), run_time=0.35)
            b.play(Indicate(stamp, color=HILITE), run_time=0.6)
        self.play(FadeOut(VGroup(root, stamp, *chips, *lines)), run_time=0.7)

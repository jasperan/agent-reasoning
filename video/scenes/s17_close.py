import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *
from scenes._shared import *


def at(b, t):
    """Hold until absolute beat offset t (seconds)."""
    b.wait(max(0.0, t - b.elapsed()))


def boxed(content, color, pad_x=0.4, pad_y=0.3):
    box = RoundedRectangle(corner_radius=0.22, width=content.width + 2 * pad_x,
                           height=content.height + 2 * pad_y, stroke_color=color, stroke_width=2.5,
                           fill_color=color, fill_opacity=0.08)
    box.move_to(content)
    return VGroup(box, content)


class S17_Close(NarratedScene):
    def construct(self):
        # ------------------------------------------------------------ b01  the whole thing
        head = T("The whole thing", HEADING, INK).move_to([0, 2.5, 0])
        c1 = boxed(model_name("gemma3:270m", "tot", size=38), ROW, 0.45, 0.35)
        c2 = boxed(Mono("AGENT_MAP", 38, GRAPH), GRAPH, 0.45, 0.35)
        c3 = boxed(Mono("stream(query)", 38, HILITE), HILITE, 0.45, 0.35)
        dots = VGroup(*[call_dot(0.6, 0.36) for _ in range(3)]).arrange(RIGHT, buff=0.15)
        c4 = boxed(VGroup(dots, T("Ollama", 32, MUTED)).arrange(DOWN, buff=0.18), DOC, 0.5, 0.3)
        c1.move_to([-3.2, 0.9, 0]); c2.move_to([3.2, 0.9, 0])
        c3.move_to([-3.2, -1.3, 0]); c4.move_to([3.2, -1.3, 0])
        arrows = [Arrow(c1.get_right() + RIGHT * 0.1, c2.get_left() + LEFT * 0.1, buff=0, color=MUTED, stroke_width=5),
                  Arrow(c2.get_bottom() + DOWN * 0.08, c3.get_top() + UP * 0.08, buff=0, color=MUTED, stroke_width=5),
                  Arrow(c3.get_right() + RIGHT * 0.1, c4.get_left() + LEFT * 0.1, buff=0, color=MUTED, stroke_width=5)]
        strip = VGroup(c1, arrows[0], c2, arrows[1], c3, arrows[2], c4)

        with self.beat("b01") as b:
            b.play(Write(head), run_time=1.0)
            at(b, b.mark("name"))
            b.play(FadeIn(c1, shift=UP * 0.3), run_time=0.8)
            for k, (nm, ch) in enumerate([("map", c2), ("gen", c3), ("calls", c4)]):
                at(b, b.mark(nm) - 0.3)
                b.play(Create(arrows[k]), run_time=0.3)
                b.play(FadeIn(ch, shift=UP * 0.3), run_time=0.7)
            b.play(LaggedStart(*[Indicate(d, color=HILITE) for d in dots], lag_ratio=0.25), run_time=1.0)

        # ------------------------------------------------------------ b02  costs
        kinds = SHAPE_NAMES
        caps = ["a few calls", "dozens", "dozens", "conversations", "a loop of steps"]
        xs = [-5.2, -2.6, 0.0, 2.6, 5.2]
        icons = [shape_icon(k, scale=1.45).move_to([x, 1.6, 0]) for k, x in zip(kinds, xs)]
        cap_m = [T(c, 24, MUTED).move_to([x, 0.5, 0]) for c, x in zip(caps, xs)]
        more = Arrow([-5.4, -0.4, 0], [5.4, -0.4, 0], buff=0, color=GRAPH, stroke_width=4)
        more_t = T("more structure", 24, MUTED).move_to([0, -0.8, 0])
        chips = [Chip("Chain of Thought 88.7", PROJ, font_size=26), Chip("Standard 81.3", INK, font_size=26),
                 Chip("Debate 72.7", HOT, font_size=26), Chip("ReAct 66.7", HOT, font_size=26)]
        VGroup(chips[0], chips[1]).arrange(RIGHT, buff=0.35).move_to([0, -1.7, 0])
        VGroup(chips[2], chips[3]).arrange(RIGHT, buff=0.35).move_to([0, -2.6, 0])

        def show(i):
            return AnimationGroup(FadeIn(icons[i], shift=UP * 0.3), FadeIn(cap_m[i], shift=UP * 0.15),
                                  lag_ratio=0.3)

        with self.beat("b02") as b:
            b.play(FadeOut(VGroup(head, strip), scale=0.3), run_time=0.7)
            b.play(show(0), run_time=0.8)
            at(b, b.at_word("Trees") - 0.05)
            b.play(show(1), run_time=0.8)
            at(b, b.at_word("loops") - 0.05)
            b.play(show(2), run_time=0.8)
            at(b, b.at_word("Debates") - 0.05)
            b.play(show(3), run_time=0.8)
            at(b, b.at_word("conversations") + 0.7)
            b.play(show(4), run_time=0.8)
            at(b, b.mark("table"))
            b.play(FadeIn(chips[0], shift=UP * 0.2), FadeIn(chips[1], shift=UP * 0.2), run_time=0.8)
            at(b, b.at_word("more") - 0.05)
            b.play(GrowArrow(more), FadeIn(more_t, shift=UP * 0.1), run_time=1.2)
            at(b, b.at_word("chain") - 0.05)
            b.play(Indicate(chips[0][1], color=HILITE), run_time=0.8)
            at(b, b.at_word("several") - 0.05)
            b.play(FadeIn(chips[2], shift=UP * 0.2), run_time=0.6)
            b.play(FadeIn(chips[3], shift=UP * 0.2), run_time=0.6)

        # ------------------------------------------------------------ b03  creed
        lines = [T("Pick the shape that fits the problem.", 40, INK),
                 T("Measure it against the baseline.", 40, INK),
                 T("The shape wraps the model. It does not replace it.", 40, HILITE)]
        for ln in lines:
            if ln.width > 12.4:
                ln.scale_to_fit_width(12.4)
        ys = [1.1, 0.0, -1.1]
        for ln, y in zip(lines, ys):
            ln.move_to([0, y, 0])
        holders = [Line([-4.2, y - 0.1, 0], [4.2, y - 0.1, 0], color=FAINT, stroke_width=2) for y in ys]

        with self.beat("b03") as b:
            gone = list(self.mobjects)
            b.play(FadeOut(*gone), FadeIn(VGroup(*holders)), run_time=0.6)
            for k in range(3):
                at(b, b.mark(["one", "two", "three"][k]))
                b.play(FadeOut(holders[k]), Write(lines[k]), run_time=1.5 if k < 2 else 2.2)
            at(b, b.at_word("not") - 0.1)
            b.play(Indicate(lines[2], color=HILITE), run_time=0.9)

        # ------------------------------------------------------------ b04  end card
        title = Mono("agent-reasoning", 56, PROJ).move_to([0, 1.5, 0])
        p1 = Mono("uv sync", 28, INK)
        p2 = Mono("&& ollama pull gemma3:270m", 28, INK)
        p3 = Mono("&& uv run agent-reasoning", 28, INK)
        top = VGroup(p1, p2).arrange(RIGHT, buff=0.3)
        cmd = VGroup(top, p3).arrange(DOWN, buff=0.25, aligned_edge=LEFT).move_to([0, -0.1, 0])
        credits = T("Animation: Manim Community Edition · Narration: Kokoro-82M, open-weight TTS", 24, MUTED)
        if credits.width > 12.2:
            credits.scale_to_fit_width(12.2)
        credits.move_to([0, -2.0, 0])

        with self.beat("b04") as b:
            b.play(FadeOut(*list(self.mobjects)), run_time=0.5)
            at(b, b.at_word("sync,") - 0.05)
            b.play(FadeIn(p1, shift=UP * 0.15), run_time=0.5)
            at(b, b.at_word("pull") - 0.05)
            b.play(FadeIn(p2, shift=UP * 0.15), run_time=0.5)
            at(b, b.mark("card"))
            b.play(Write(title), FadeIn(p3, shift=UP * 0.15), run_time=1.0)
            at(b, b.at_word("Agent") - 0.05)
            b.play(FadeIn(credits, shift=UP * 0.1), Indicate(title, color=HILITE), run_time=0.9)
        self.silence(2.6)
        self.play(FadeOut(*self.mobjects), run_time=1.0)

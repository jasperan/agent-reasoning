import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *
from scenes._shared import *


def at(b, t):
    """Hold until absolute beat offset t (seconds from beat start)."""
    d = t - b.elapsed()
    if d > 0.03:
        b.wait(d)


class S02_Interceptor(NarratedScene):
    def construct(self):
        play_chapter_card(self, "Part 1", "The plumbing")
        header = SectionHeader("Part 1 · The plumbing", "ReasoningInterceptor")

        # ------------------------------------------------------------------ b01: drop-in client
        with self.beat("b01") as b:
            lines = ["from agent_reasoning import ReasoningInterceptor",
                     "client = ReasoningInterceptor()",
                     "response = client.generate(",
                     '    model="gemma3:270m+tot",',
                     '    prompt="...",',
                     ")"]
            code = CodeBlock(lines, lang="python", font_size=28).move_to([0, 0.2, 0])
            hl = code.highlight(2, 5, color=HILITE)
            k = lines[3].index("+tot")
            span = SurroundingRectangle(code.chars(3, k, k + 4), color=GRAPH, buff=0.05, stroke_width=3,
                                        fill_color=GRAPH, fill_opacity=0.3)
            call = VGroup(*[code.line(i) for i in range(2, 6)])

            b.play(FadeIn(header, shift=DOWN * 0.2), FadeIn(code.panel), run_time=0.6)
            b.play(FadeIn(code.line(0), shift=RIGHT * 0.2), run_time=0.6)
            at(b, 1.4)
            b.play(Indicate(code.line(0), color=HILITE, scale_factor=1.04), run_time=0.8)
            at(b, 2.5)
            b.play(FadeIn(code.line(1), shift=RIGHT * 0.2), run_time=0.6)
            at(b, 3.4)
            b.play(Indicate(code.line(1), color=HILITE, scale_factor=1.04), run_time=0.8)
            at(b, 4.4)
            b.play(Indicate(code.panel, color=GRAPH, scale_factor=1.03), run_time=0.7)
            at(b, 5.2)
            b.play(FadeIn(call, shift=RIGHT * 0.2), run_time=0.9)
            at(b, 6.2)
            b.play(Indicate(code.chars(2, 18, 26), color=HILITE), run_time=0.8)
            b.wait_until("code")
            b.play(FadeIn(hl), Create(span), run_time=0.5)

        # ------------------------------------------------------------------ b02: split at '+'
        with self.beat("b02") as b:
            name = model_name("gemma3:270m", "tot", 44).move_to([0, 0.4, 0])
            px = name.plus.get_center()[0]
            split = Line([px, -0.5, 0], [px, 1.3, 0], color=HILITE, stroke_width=4).set_z_index(-1)
            sh = 1.1
            bx1, bx2 = name.base.get_left()[0] - sh, name.base.get_right()[0] - sh
            tx1, tx2 = name.tag.get_left()[0] + sh, name.tag.get_right()[0] + sh
            ybr = -0.25
            brace1 = Brace(Line([bx1, ybr, 0], [bx2, ybr, 0]), DOWN, color=ROW)
            brace2 = Brace(Line([tx1, ybr, 0], [tx2, ybr, 0]), DOWN, color=GRAPH)
            lab1 = T("base model", BODY, ROW).next_to(brace1, DOWN, buff=0.15)
            lab2 = T("strategy, lowercased", BODY, GRAPH).next_to(brace2, DOWN, buff=0.15)

            b.play(FadeOut(VGroup(code.panel, code.text, hl, span), shift=DOWN * 0.2),
                   FadeIn(VGroup(name.base, name.plus, name.tag), shift=UP * 0.2), run_time=0.8)
            at(b, 1.5)
            b.play(Create(split), run_time=1.2)
            b.wait_until("base")
            b.play(name.base.animate.shift(LEFT * sh), GrowFromCenter(brace1), run_time=0.8)
            b.play(FadeIn(lab1, shift=UP * 0.15), run_time=0.5)
            b.wait_until("tag")
            b.play(name.tag.animate.shift(RIGHT * sh), GrowFromCenter(brace2), run_time=0.8)
            b.play(FadeIn(lab2, shift=UP * 0.15), run_time=0.5)

        # ------------------------------------------------------------------ b03: AGENT_MAP
        with self.beat("b03") as b:
            rows = [["cot", "CoTAgent"], ["chain_of_thought", "CoTAgent"], ["tot", "ToTAgent"],
                    ["tree_of_thoughts", "ToTAgent"], ["rlm", "RecursiveAgent"], ["...", "..."]]
            table = RowTable(["key", "class"], rows, col_widths=[3.5, 3.0], header_color=GRAPH, font_size=24)
            table.move_to([-3.3, 0.2, 0])
            for r in range(len(rows)):
                table.cell(r, 0).set_color(INK)
                table.cell(r, 1).set_color(DOC)
            table.cell(5, 0).set_color(MUTED)
            table.cell(5, 1).set_color(MUTED)
            tx0 = table.get_left()[0]

            amap = Mono("AGENT_MAP", 32, GRAPH).move_to([3.7, 2.25, 0])

            def counter(x, caption, color):
                tr = ValueTracker(0)
                num = DecimalNumber(0, num_decimal_places=0, font_size=130, color=color)
                num.add_updater(lambda m, tr=tr: m.set_value(tr.get_value()))
                num.move_to([x, 0.95, 0])
                cap = T(caption, HEADING, color).move_to([x, -0.35, 0])
                return tr, num, cap

            ktr, knum, kcap = counter(2.4, "keys", GRAPH)
            ctr, cnum, ccap = counter(5.2, "classes", DOC)

            r_alias = [table.row_rect(r) for r in range(4)]
            underlines = VGroup(*[Underline(table.cell(r, 1), color=PROJ, buff=0.06, stroke_width=4)
                                  for r in range(4)])

            chip = Chip("not-a-strategy", HOT, font_size=26).move_to([3.8, -1.15, 0])
            warn = Chip("warning", HOT, filled=True, font_size=24).move_to([5.45, -2.05, 0])
            ry = -2.75
            frame = Rectangle(width=6.5, height=0.68, stroke_color=PROJ, stroke_width=2.5,
                              fill_color=PROJ, fill_opacity=0.1).move_to([-3.3, ry, 0])
            kcell = T("standard", 26, PROJ, weight=BOLD)
            ccell = T("StandardAgent", 26, PROJ, weight=BOLD)
            kcell.move_to([tx0 + 0.25, ry, 0], aligned_edge=LEFT)
            ccell.move_to([tx0 + 3.5 + 0.25, ry, 0], aligned_edge=LEFT)
            newrow = VGroup(frame, kcell, ccell)
            path = VMobject().set_points_as_corners([[3.8, -1.5, 0], [3.8, ry, 0], [0.12, ry, 0]])
            dashed = DashedVMobject(path.set_stroke(HOT, 4), num_dashes=22)
            tip = Triangle(color=HOT, fill_color=HOT, fill_opacity=1.0, stroke_width=0).scale(0.13)
            tip.rotate(PI / 2)  # point left
            tip.move_to([0.05, ry, 0])

            b.play(FadeOut(VGroup(name.base, name.plus, name.tag, split, brace1, brace2, lab1, lab2),
                           shift=DOWN * 0.2), run_time=0.5)
            b.play(FadeIn(table, shift=RIGHT * 0.3), run_time=1.5)
            at(b, 2.7)
            b.play(Write(amap), run_time=0.8)
            b.wait_until("keys")
            b.play(FadeIn(knum), FadeIn(kcap, shift=UP * 0.15), run_time=0.3)
            b.play(ktr.animate.set_value(31), run_time=1.3, rate_func=smooth)
            at(b, 5.3)
            b.play(FadeIn(r_alias[0]), FadeIn(r_alias[1]), run_time=0.4)
            at(b, 6.5)
            b.play(FadeOut(r_alias[0]), FadeOut(r_alias[1]), FadeIn(r_alias[2]), FadeIn(r_alias[3]), run_time=0.4)
            at(b, 7.7)
            b.play(FadeOut(r_alias[2]), FadeOut(r_alias[3]), run_time=0.3)
            b.wait_until("classes")
            b.play(FadeIn(cnum), FadeIn(ccap, shift=UP * 0.15), run_time=0.3)
            b.play(ctr.animate.set_value(16), run_time=1.1, rate_func=smooth)
            b.play(Create(underlines), run_time=0.8)
            b.wait_until("unknown")
            b.play(FadeIn(chip, shift=LEFT * 0.4), run_time=0.6)
            at(b, 12.4)
            b.play(FadeIn(warn, scale=0.8), run_time=0.4)
            at(b, 12.9)
            b.play(Create(dashed), run_time=0.9)
            b.play(FadeIn(tip), FadeIn(newrow, shift=RIGHT * 0.3), run_time=0.5)

        # ------------------------------------------------------------------ b04: build agent + stream
        with self.beat("b04") as b:
            knum.clear_updaters()
            cnum.clear_updaters()
            stage = VGroup(table, amap, knum, kcap, cnum, ccap, underlines, chip, warn, dashed, tip, newrow)
            box = RoundedRectangle(corner_radius=0.2, width=2.4, height=1.8, stroke_color=GRAPH,
                                   stroke_width=4, fill_color=PANEL, fill_opacity=1).move_to([-5.3, 0.2, 0])
            blab = T("agent", HEADING, INK).move_to(box)
            cap1 = Mono("ToTAgent(model=base)", 24, MUTED).move_to([0, 0, 0]).next_to(box, DOWN, buff=0.3)
            cap1.align_to([-6.5, 0, 0], LEFT)
            lane = Arrow([-4.1, 0.2, 0], [6.5, 0.2, 0], buff=0, color=FAINT, stroke_width=3)
            lane.set_z_index(-1)
            step = 1.72
            slot0 = -3.2
            packets = [call_pill("response", 22) for _ in range(5)]
            done = Chip("done: true", PROJ, filled=True, font_size=22)
            for p in packets + [done]:
                p.move_to([slot0, 0.2, 0])
            note = VGroup(Mono("stream=False", 24, MUTED),
                          Arrow(LEFT * 0.4, RIGHT * 0.4, buff=0, color=MUTED, stroke_width=4),
                          T("joined into one string", 30, MUTED)).arrange(RIGHT, buff=0.25)
            note.move_to([0, -2.4, 0])
            joined = Chip("one string", DOC, filled=True, font_size=30).move_to([0.2, -1.1, 0])

            b.play(FadeOut(stage, shift=DOWN * 0.2), run_time=0.6)
            b.play(FadeIn(box, shift=RIGHT * 0.3), FadeIn(blab, shift=RIGHT * 0.3), run_time=0.6)
            b.play(FadeIn(cap1, shift=UP * 0.15), run_time=0.6)
            at(b, 2.6)
            b.play(Create(lane), run_time=1.2)
            b.wait_until("stream")
            sent = []
            for i, p in enumerate(packets):
                at(b, 4.1 + 0.7 * i)
                moves = [q.animate.shift(RIGHT * step) for q in sent]
                b.play(FadeIn(p, shift=RIGHT * 0.9), *moves, run_time=0.6)
                sent.append(p)
            at(b, 7.9)
            b.play(FadeIn(done, shift=RIGHT * 0.9), *[q.animate.shift(RIGHT * step) for q in sent], run_time=0.6)
            b.play(Indicate(done.label, color=HILITE), run_time=0.7)
            at(b, 9.4)
            b.play(FadeIn(note, shift=UP * 0.15), run_time=0.8)
            at(b, 10.7)
            b.play(*[p.animate.move_to([0.2, -1.1, 0]).fade_to(0) for p in packets],
                   FadeIn(joined, scale=0.8), run_time=1.0)

        # ------------------------------------------------------------------ b05: chat
        with self.beat("b05") as b:
            card = DocCard([("role", '"user"'), ("content", '"Why is the sky blue?"')], title="message",
                           color=ROW, font_size=22).move_to([0, 0.9, 0])
            l1 = Mono("USER: Why is the sky blue?", 26, INK)
            l2 = Mono("ASSISTANT:", 26, PROJ)
            l2.next_to(l1, DOWN, buff=0.3).align_to(l1, LEFT)
            txt = VGroup(l1, l2)
            panel = RoundedRectangle(corner_radius=0.15, width=txt.width + 0.7, height=txt.height + 0.7,
                                     stroke_color=FAINT, stroke_width=2, fill_color="#0B0B0B", fill_opacity=1)
            panel.move_to([-1.0, -2.0, 0])
            txt.move_to(panel)
            arrow = Arrow([-1.0, -0.45, 0], [-1.0, panel.get_top()[1] + 0.08, 0], buff=0, color=MUTED,
                          stroke_width=5)
            gen_arrow = Arrow([panel.get_right()[0] + 0.15, -2.0, 0], [panel.get_right()[0] + 1.15, -2.0, 0],
                              buff=0, color=GRAPH, stroke_width=5)
            gen_lab = Mono("generate()", 26, GRAPH).next_to(gen_arrow, RIGHT, buff=0.2)
            packs = VGroup(*packets, done, joined, lane, box, blab, cap1, note)

            b.play(FadeOut(packs, shift=DOWN * 0.2), run_time=0.6)
            b.play(FadeIn(card, shift=RIGHT * 0.3), run_time=0.8)
            b.wait_until("flat")
            b.play(GrowArrow(arrow), FadeIn(panel), run_time=0.6)
            at(b, 3.7)
            b.play(Write(l1), run_time=1.2)
            at(b, 5.6)
            b.play(Write(l2), run_time=0.6)
            at(b, 6.5)
            b.play(GrowArrow(gen_arrow), FadeIn(gen_lab, shift=UP * 0.15), run_time=0.6)
        self.play(FadeOut(*self.mobjects), run_time=0.8)

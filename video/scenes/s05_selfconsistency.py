import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *
from scenes._shared import *

XS = [-5.0 + 2.5 * i for i in range(5)]
CARD_Y = 0.0
ANSWERS = ["A", "A", "B", "A", None]      # illustrative


def at(b, t):
    b.wait(max(0.0, t - b.elapsed()))


def glyphs(term, i, a, b):
    return VGroup(*[g for g in term._cells[i][a:b] if g is not None])


class S05_SelfConsistency(NarratedScene):
    def construct(self):
        header = SectionHeader("Part 2 · Lines", "Self-Consistency")

        # ------------------------------------------------------------ b01
        with self.beat("b01") as b:
            query = Chip("same question", ROW, filled=False, font_size=HEADING).move_to([0, 2.8, 0])
            b.play(FadeIn(header, shift=DOWN * 0.2), FadeIn(query, shift=DOWN * 0.2), run_time=0.8)
            pills, wires = [], []
            for i, x in enumerate(XS):
                p = call_pill("call", LABEL).move_to([x, 1.75, 0])
                w = Line(query.get_bottom(), p.get_top(), color=GRAPH, stroke_width=4.5).set_z_index(-1)
                p.set_z_index(3)
                pills.append(p)
                wires.append(w)
            for i, t in enumerate([1.2, 2.1, 3.0, 3.8, 4.5]):
                at(b, t)
                b.play(Create(wires[i]), FadeIn(pills[i], shift=DOWN * 0.3), run_time=0.6)
            cards = []
            for i, x in enumerate(XS):
                c = RoundedRectangle(corner_radius=0.18, width=2.3, height=2.5, stroke_color=FAINT,
                                     stroke_width=2.5, fill_color=PANEL, fill_opacity=1).move_to([x, CARD_Y, 0])
                t = T(f"path {i + 1}", LABEL, MUTED).move_to([x, CARD_Y + 0.88, 0])
                cards.append(VGroup(c, t))
            meter = CallMeter("LLM calls").move_to([3.4, -2.9, 0])
            b.wait_until("five")
            b.play(LaggedStart(*[FadeIn(c, scale=0.85) for c in cards], lag_ratio=0.12),
                   *[p.animate.move_to([x, CARD_Y + 0.3, 0]) for p, x in zip(pills, XS)],
                   FadeOut(VGroup(*wires)), FadeIn(meter), run_time=1.0)
            b.play(meter.tracker.animate(rate_func=linear).set_value(5), run_time=1.2)
            tag = Chip("temperature 0.7", DOC, filled=False, font_size=LABEL).move_to([-3.2, -2.9, 0])
            at(b, 7.1)
            b.play(FadeIn(tag, shift=UP * 0.2), run_time=0.7)
            at(b, 9.0)
            b.play(LaggedStart(*[Indicate(c[1], color=HILITE) for c in cards], lag_ratio=0.15), run_time=0.9)

        # ------------------------------------------------------------ b02
        with self.beat("b02") as b:
            tails = []
            for i, (x, a) in enumerate(zip(XS, ANSWERS)):
                if a is None:
                    tl = Mono("(no phrase)", 20, MUTED)
                else:
                    tl = Mono(f"Final\nAnswer: {a}", 20, INK, line_spacing=0.9)
                tl.move_to([x - 1.0, CARD_Y - 0.55, 0], aligned_edge=LEFT)
                tails.append(tl)
            for tl, t in zip(tails, [1.0, 1.8, 2.6, 3.2, 3.7]):
                at(b, t)
                b.play(FadeIn(tl, shift=RIGHT * 0.2), run_time=0.5)
            b.wait_until("extract")
            chips = []
            for i, (x, a) in enumerate(zip(XS, ANSWERS)):
                chip = Chip(a or "Unknown", PROJ if a else HOT, filled=False, font_size=LABEL)
                chip.move_to(tails[i].get_center() + (RIGHT * 0.2 if a else ORIGIN))
                chips.append(chip)
            for c, x in zip(chips, XS):
                c.move_to([x, CARD_Y - 1.3, 0])
            b.play(*[FadeIn(c, scale=0.6) for c in chips], *[t.animate.set_opacity(0.35) for t in tails],
                   run_time=0.4)
            b.play(*[c.animate.move_to([x, -2.05, 0]) for c, x in zip(chips, XS)], run_time=0.7)
            at(b, 5.3)
            b.play(LaggedStart(*[Indicate(c.label, color=HILITE) for c in chips[:4]], lag_ratio=0.25),
                   run_time=1.0)
            at(b, 6.6)
            b.play(Indicate(tails[4], color=HILITE), run_time=0.8)
            at(b, 8.6)
            b.play(Indicate(chips[4].label, color=HILITE), run_time=0.7)

        # ------------------------------------------------------------ b03
        with self.beat("b03") as b:
            bars = HBars([("A", 3, ROW), ("B", 1, ROW), ("Unknown", 1, HOT)], vmax=3, bar_len=5.3, row_h=0.95, num_size=LABEL + 4,
                         fmt="{:.0f}", num_column=False).move_to([0, 0.5, 0])
            bars.shift(RIGHT * (0.2 - bars.axis.get_center()[0]))
            ys = [bar.get_center()[1] for bar in bars.bars]
            tgt = {0: [-5.7, ys[0]], 1: [-4.8, ys[0]], 3: [-3.9, ys[0]], 2: [-5.7, ys[1]], 4: [-5.3, ys[2]]}
            b.play(FadeOut(VGroup(query, *pills, *cards, *tails, meter, tag)), run_time=0.6)
            b.play(*[chips[i].animate.move_to([*tgt[i], 0]) for i in range(5)], run_time=1.2)
            bars.axis.set_stroke(opacity=0)
            self.add(bars)
            b.play(bars.axis.animate.set_stroke(opacity=1), run_time=0.4)
            at(b, 2.3)
            b.play(LaggedStart(*[Indicate(chips[i].label, color=HILITE) for i in (0, 1, 3)], lag_ratio=0.3),
                   run_time=1.0)
            b.play(Indicate(chips[2].label, color=HILITE), Indicate(chips[4].label, color=HILITE), run_time=0.5)
            b.wait_until("tally")
            b.play(bars.grow_all(run_time=1.2, lag=0.35), run_time=2.0)
            b.wait_until("win")
            for i in range(3):
                bars.bars[i].clear_updaters()
            win = Mono("Majority Logic: A (3/5 votes)", 30, PROJ).move_to([0, -1.9, 0])
            dim = [bars.bars[1], bars.bars[2], bars.nums[1], bars.nums[2], bars.labels[1], bars.labels[2]]
            b.play(bars.bars[0].animate.set_fill(PROJ, opacity=0.95),
                   *[m.animate.set_opacity(0.4) for m in dim],
                   chips[2].animate.fade_to(0.4), chips[4].animate.fade_to(0.4), run_time=0.7)
            b.play(Write(win), Indicate(bars.nums[0], color=HILITE), run_time=1.0)

        # ------------------------------------------------------------ b04
        with self.beat("b04") as b:
            lines = ["[ConsistencyAgent]: Processing query via ...",
                     "  Sample 1: Unknown",
                     "  Sample 2: Unknown",
                     "  Sample 3: <answer>",
                     "Majority Logic: Unknown (2/3 votes)"]
            term = Terminal(lines, title="benchmark_output.txt", font_size=26).move_to([0, 0.1, 0])
            glyphs(term, 0, 0, len(lines[0])).set_color("#888888")
            for i in range(1, 5):
                term.line(i).set_opacity(0)
            b.play(FadeOut(VGroup(bars, win, *chips)), run_time=0.6)
            b.play(FadeIn(term, shift=UP * 0.3), run_time=0.8)
            cap = T("gemma3:270m, three samples", LABEL, MUTED).move_to([0, -2.3, 0])
            b.wait_until("real")
            at(b, 3.1)
            b.play(FadeIn(cap, shift=UP * 0.2), run_time=0.6)
            at(b, 5.0)
            b.play(term.line(1).animate.set_opacity(1), run_time=0.5)
            at(b, 5.8)
            b.play(term.line(2).animate.set_opacity(1), run_time=0.5)
            at(b, 6.4)
            b.play(glyphs(term, 1, 12, 19).animate.set_color(HOT), glyphs(term, 2, 12, 19).animate.set_color(HOT),
                   run_time=0.5)
            at(b, 7.5)
            b.play(term.line(3).animate.set_opacity(1), run_time=0.5)
            at(b, 8.6)
            b.play(glyphs(term, 3, 12, 20).animate.set_color(HOT), Indicate(glyphs(term, 3, 12, 20), color=HOT),
                   run_time=0.7)
            at(b, 10.0)
            b.play(term.line(4).animate.set_opacity(1), run_time=0.5)
            at(b, 10.9)
            b.play(glyphs(term, 4, 16, 23).animate.set_color(HOT), run_time=0.5)
            at(b, 11.7)
            b.play(Indicate(glyphs(term, 4, 24, 35), color=HILITE), run_time=0.9)
            m = motto("A vote is only as good as its extraction.")
            m.move_to([0, 0.2, 0])
            b.wait_until("motto")
            b.play(FadeOut(VGroup(term, cap, header)), run_time=0.5)
            b.play(Write(m), run_time=1.2)
            b.wait(max(0.0, b.remaining() - 0.7))
            b.play(FadeOut(*self.mobjects), run_time=0.6)

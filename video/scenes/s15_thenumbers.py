import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *
from scenes._shared import *
from script import ACCURACY, BASELINE_AVG


def at(b, t):
    """Hold until absolute beat offset t (seconds)."""
    b.wait(max(0.0, t - b.elapsed()))


def bracket(x, y_top, y_bot, color, label, label_size=SMALL):
    pts = [[x - 0.14, y_top, 0], [x, y_top, 0], [x, y_bot, 0], [x - 0.14, y_bot, 0]]
    br = VMobject(stroke_color=color, stroke_width=3).set_points_as_corners(pts)
    t = T(label, label_size, color).next_to(br, RIGHT, buff=0.12)
    return VGroup(br, t)


def axis_ticks(h, vals, size=22):
    g = VGroup()
    y = h.axis.get_bottom()[1] - 0.05
    for v in vals:
        x = h.x_at(v)
        g.add(Line([x, y, 0], [x, y - 0.1, 0], color=FAINT, stroke_width=2))
        g.add(T(f"{v:g}", size, MUTED).move_to([x, y - 0.3, 0]))
    return g


def dataset_card(name, subject):
    n = Mono(name, 32, GRAPH)
    s = T(subject, 30, MUTED)
    inner = VGroup(n, s).arrange(DOWN, buff=0.14)
    box = RoundedRectangle(corner_radius=0.15, width=max(3.7, inner.width + 0.6), height=inner.height + 0.6,
                           stroke_color=GRAPH, stroke_width=2.5, fill_color=GRAPH, fill_opacity=0.08)
    box.move_to(inner)
    return VGroup(box, inner)


class S15_TheNumbers(NarratedScene):
    def construct(self):
        play_chapter_card(self, "Part 4", "The numbers")
        header = SectionHeader("Part 4 · Accuracy", "qwen3.5:9b · README.md")
        self.add(header)

        # ------------------------------------------------------------ b01
        with self.beat("b01") as b:
            m1 = Mono("qwen3.5:9b", 36, ROW)
            m2 = Mono("9.7B", 36, ROW)
            m3 = Mono("Q4_K_M", 36, ROW)
            dot1, dot2 = T("·", 36, MUTED), T("·", 36, MUTED)
            row = VGroup(m1, dot1, m2, dot2, m3).arrange(RIGHT, buff=0.3)
            box = RoundedRectangle(corner_radius=0.25, width=row.width + 0.7, height=row.height + 0.5,
                                   stroke_color=ROW, stroke_width=2.5, fill_color=ROW, fill_opacity=0.08)
            card = VGroup(box, row).move_to([0, 0.7, 0])
            fifty = T("50 questions each", 36, MUTED).next_to(card, DOWN, buff=0.35)
            b.play(FadeIn(box), Write(m1), run_time=1.0)
            at(b, 1.3)
            b.play(Indicate(m1, color=HILITE, scale_factor=1.08), run_time=0.8)
            at(b, 2.1)
            b.play(Indicate(box, color=HILITE, scale_factor=1.02), run_time=0.6)
            at(b, b.at_word("nine-point-seven-billion-parameter") - 0.05)
            b.play(FadeIn(VGroup(dot1, m2), shift=UP * 0.15), run_time=0.6)
            at(b, 3.7)
            b.play(Indicate(m2, color=HILITE), run_time=0.9)
            at(b, 4.7)
            b.play(Indicate(m1, color=HILITE), run_time=0.7)
            at(b, b.at_word("Qwen") - 0.05)
            b.play(FadeIn(VGroup(dot2, m3), shift=UP * 0.15), run_time=0.6)
            at(b, b.at_word("fifty") - 0.05)
            b.play(FadeIn(fifty, shift=UP * 0.2), run_time=0.6)
            at(b, b.at_word("questions") + 0.6)
            b.play(Indicate(fifty, color=HILITE), run_time=0.9)
            at(b, b.at_word("from") + 0.1)
            b.play(Indicate(row, color=HILITE, scale_factor=1.04), run_time=0.9)
            cards = [dataset_card("GSM8K", "math"), dataset_card("MMLU", "knowledge"),
                     dataset_card("ARC-Challenge", "science")]
            g = VGroup(*cards).arrange(RIGHT, buff=0.3).move_to([0, -0.9, 0])
            at(b, b.at_word("G"))
            b.play(FadeIn(cards[0], shift=UP * 0.3), VGroup(card, fifty).animate.shift(UP * 0.9), run_time=0.7)
            at(b, b.at_word("M", 2))
            b.play(FadeIn(cards[1], shift=UP * 0.3), run_time=0.7)
            at(b, b.at_word("A"))
            b.play(FadeIn(cards[2], shift=UP * 0.3), run_time=0.7)

        # ------------------------------------------------------------ b02
        rows = []
        for n, _g, _m, _a, avg in ACCURACY:
            col = INK if n == "Standard" else (PROJ if avg > BASELINE_AVG else HOT)
            rows.append((n, avg, col))
        h = HBars(rows, bar_len=4.8, row_h=0.5, label_size=28, num_size=44, fmt="{:.1f}", num_column=True)
        h.move_to([0, -0.1, 0])
        ticks = axis_ticks(h, [0, 50, 100])
        base = h.baseline(BASELINE_AVG, HILITE, "baseline 81.3", label_size=SMALL)
        h.axis.set_stroke(opacity=0)
        ticks.set_opacity(0)
        row_y = [bar.get_center()[1] for bar in h.bars]
        idx = {n: i for i, (n, _, _) in enumerate(rows)}

        with self.beat("b02") as b:
            self.add(h, ticks)
            b.play(FadeOut(VGroup(box, row, fifty, *cards)),
                   h.axis.animate.set_stroke(opacity=1), ticks.animate.set_opacity(1), run_time=0.7)
            at(b, b.at_word("averages") - 0.1)
            b.play(h.grow(idx["Standard"], run_time=1.5))
            b.play(Create(base[0]), FadeIn(base[1], shift=DOWN * 0.15), run_time=0.8)
            chips = [Chip("GSM8K 96.0", ROW, font_size=26), Chip("MMLU 66.0", HOT, font_size=26),
                     Chip("ARC-C 82.0", ROW, font_size=26)]
            cg = VGroup(*chips).arrange(DOWN, buff=0.12, aligned_edge=LEFT)
            cg.move_to([0, (row_y[6] + row_y[8]) / 2, 0]).align_to(h.axis, LEFT).shift(RIGHT * 0.5)
            at(b, b.mark("std"))
            b.play(FadeIn(chips[0], shift=UP * 0.2), run_time=0.5)
            at(b, b.at_word("sixty-six") - 0.1)
            b.play(FadeIn(chips[1], shift=UP * 0.2), run_time=0.5)
            at(b, b.at_word("U") - 0.3)
            b.play(FadeIn(chips[2], shift=UP * 0.2), run_time=0.5)

        # ------------------------------------------------------------ b03
        with self.beat("b03") as b:
            b.play(FadeOut(VGroup(*chips)), run_time=0.4)
            b.play(h.grow(idx["Chain of Thought"], run_time=1.8))
            b.play(Indicate(h.labels[idx["Chain of Thought"]], color=HILITE), run_time=0.6)
            at(b, b.mark("rec"))
            b.play(h.grow(idx["Recursive"], run_time=1.3))
            at(b, b.mark("tie"))
            b.play(h.grow(idx["Self-Consistency"], run_time=1.2),
                   h.grow(idx["Tree of Thoughts"], run_time=1.2))
            tie = bracket(h.x_at(100) + 1.15, row_y[idx["Self-Consistency"]] + 0.17,
                          row_y[idx["Tree of Thoughts"]] - 0.17, GRAPH, "tie")
            at(b, b.at_word("tie") - 0.1)
            b.play(Create(tie[0]), FadeIn(tie[1], shift=LEFT * 0.15), run_time=0.6)

        # ------------------------------------------------------------ b04
        with self.beat("b04") as b:
            below = bracket(h.x_at(100) + 1.15, row_y[5] + 0.18, row_y[10] - 0.18, HOT,
                            "below the\nbaseline", label_size=SMALL)
            at(b, b.at_word("below") - 0.05)
            b.play(FadeOut(tie), Create(below[0]), FadeIn(below[1], shift=LEFT * 0.15), run_time=0.9)
            names = [("Self-reflection,", "Self-Reflection"), ("Refinement", "Refinement Loop"),
                     ("Socratic,", "Socratic"), ("Debate,", "Debate"), ("Decomposed,", "Decomposed"),
                     ("ReAct,", "ReAct")]
            for w, key in names:
                at(b, b.at_word(w) - (0.0 if key != "Socratic" else 0.0))
                b.play(h.grow(idx[key], run_time=1.0))
            b.play(Indicate(h.labels[idx["ReAct"]], color=HILITE), run_time=0.6)

        # ------------------------------------------------------------ b05
        pairs = [("MMLU", "Standard", 66.0, "Chain of Thought", 82.0),
                 ("ARC-C", "Standard", 82.0, "Chain of Thought", 90.0),
                 ("GSM8K", "Standard", 96.0, "Chain of Thought", 94.0)]
        for ds, _s, sv, _c, cv in pairs:  # check against ACCURACY
            col = {"GSM8K": 1, "MMLU": 2, "ARC-C": 3}[ds]
            assert dict((r[0], r[col]) for r in ACCURACY)["Standard"] == sv
            assert dict((r[0], r[col]) for r in ACCURACY)["Chain of Thought"] == cv
        g_rows = []
        for ds, s, sv, c, cv in pairs:
            g_rows += [(s, sv, INK), (c, cv, ROW)]
        h2 = HBars(g_rows, bar_len=4.4, row_h=0.8, label_size=28, num_size=44, fmt="{:.1f}", num_column=True)
        h2.move_to([0.8, 0.5, 0])
        ticks2 = axis_ticks(h2, [0, 50, 100])
        y2 = [bar.get_center()[1] for bar in h2.bars]
        ds_labels = VGroup()
        seps = VGroup()
        x_left = min(l.get_left()[0] for l in h2.labels)
        for k, (ds, *_r) in enumerate(pairs):
            yc = (y2[2 * k] + y2[2 * k + 1]) / 2
            ds_labels.add(T(ds, 30, GRAPH, weight=BOLD).move_to([-5.6, yc, 0]))
            if k > 0:
                yy = (y2[2 * k - 1] + y2[2 * k]) / 2
                seps.add(Line([-6.3, yy, 0], [h2.x_at(100) + 0.9, yy, 0], color=FAINT, stroke_width=1.5))
        h2.axis.set_stroke(opacity=0)
        ticks2.set_opacity(0)
        ds_labels.set_opacity(0)
        seps.set_stroke(opacity=0)
        tag16 = T("+16", 40, PROJ, weight=BOLD).move_to([h2.x_at(100) + 1.45, (y2[0] + y2[1]) / 2, 0])
        tag8 = T("+8", 40, PROJ, weight=BOLD).move_to([h2.x_at(100) + 1.45, (y2[2] + y2[3]) / 2, 0])
        note = T("96 · tied by Recursive, Tree of Thoughts, Self-Reflection", 30, HILITE)
        note.move_to([0.4, y2[5] - 1.15, 0])
        if note.width > 11.5:
            note.scale_to_fit_width(11.5)

        with self.beat("b05") as b:
            self.add(h2, ticks2, ds_labels, seps)
            b.play(FadeOut(VGroup(h, ticks, base, below), run_time=0.6),
                   h2.axis.animate.set_stroke(opacity=1), ticks2.animate.set_opacity(1),
                   ds_labels.animate.set_opacity(1), seps.animate.set_stroke(opacity=1), run_time=0.8)
            self.remove(h)
            at(b, b.at_word("reasoning") - 0.3)
            b.play(LaggedStart(*[h2.labels[i].animate.set_opacity(1) for i in range(6)], lag_ratio=0.25),
                   run_time=1.5)
            at(b, b.at_word("knowledge") - 0.1)
            b.play(Indicate(ds_labels[0], color=HILITE), run_time=0.9)
            at(b, b.mark("mmlu"))
            b.play(h2.grow(0, run_time=0.9))
            at(b, b.at_word("adds"))
            b.play(h2.grow(1, run_time=1.2))
            at(b, b.at_word("points") - 0.05)
            b.play(FadeIn(tag16, scale=1.3), run_time=0.5)
            at(b, b.mark("arc"))
            b.play(h2.grow(2, run_time=0.7))
            b.play(h2.grow(3, run_time=0.9))
            b.play(FadeIn(tag8, scale=1.3), run_time=0.5)
            at(b, b.mark("gsm"))
            b.play(h2.grow(4, run_time=1.0), h2.grow(5, run_time=1.0))
            at(b, b.at_word("Recursive,") - 0.05)
            b.play(FadeIn(note, shift=UP * 0.2), run_time=0.7)
            b.wait(max(0.0, b.remaining() - 0.9))
            b.play(FadeOut(*self.mobjects), run_time=min(0.8, max(0.3, b.remaining())))

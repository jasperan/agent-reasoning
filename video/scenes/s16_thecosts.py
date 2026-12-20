import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *
from scenes._shared import *
from script import ARENA_SECONDS, CALLS


def at(b, t):
    """Hold until absolute beat offset t (seconds)."""
    b.wait(max(0.0, t - b.elapsed()))


def axis_ticks(h, vals, size=20):
    g = VGroup()
    y = h.axis.get_bottom()[1] - 0.05
    for v in vals:
        x = h.x_at(v)
        g.add(Line([x, y, 0], [x, y - 0.1, 0], color=FAINT, stroke_width=2))
        g.add(T(f"{v:g}", size, MUTED).move_to([x, y - 0.3, 0]))
    return g


def mono_chip(text, color, size=24):
    t = Mono(text, size, color)
    box = RoundedRectangle(corner_radius=0.2, width=t.width + 0.5, height=0.56 * size / 22,
                           stroke_color=color, stroke_width=2.5, fill_color=color, fill_opacity=0.1)
    box.move_to(t)
    return VGroup(box, t)


TERMINAL_LINES = [
    "[Step 3/3 - Exploring branches]",
    "  Path Score: 1.0",
    "  Path Score: 1.0",
    "  Path Score: 1.0",
    "  Path Score: 1.0",
    "[Best Logic Trace selected. Generating Final Answer]",
    "**Final Answer:**",
    "1. Pour water from the 5-gallon jug into the 3-gallon jug.",
    "2. You now have 5 gallons of water in the 3-gallon jug.",
]


class S16_TheCosts(NarratedScene):
    def construct(self):
        header = SectionHeader("Part 4 · Cost", "arena_report.md · benchmark_output.txt")
        self.add(header)

        # ------------------------------------------------------------ b01  seconds
        arena_col = {"Standard": INK, "Consistency": DOC, "Tree of Thoughts": DOC,
                     "Least-to-Most": HOT, "Decomposed": HOT}
        rows = [(n, s, arena_col.get(n, ROW)) for n, s in ARENA_SECONDS]
        h = HBars(rows, vmax=100, bar_len=4.6, row_h=0.5, label_size=26, num_size=44,
                  fmt="{:.2f}", num_column=False)
        h.move_to([0, -0.3, 0])
        ticks = axis_ticks(h, [0, 25, 50, 75, 100])
        unit = T("seconds", 24, MUTED).move_to([h.x_at(50), ticks[1].get_y() - 0.35, 0])
        h.axis.set_stroke(opacity=0)
        ticks.set_opacity(0)
        unit.set_opacity(0)
        ix = {n: i for i, (n, _) in enumerate(ARENA_SECONDS)}

        with self.beat("b01") as b:
            self.add(h, ticks, unit)
            b.play(h.axis.animate.set_stroke(opacity=1), ticks.animate.set_opacity(1),
                   unit.animate.set_opacity(1), run_time=0.8)
            at(b, 0.9)
            b.play(LaggedStart(*[h.labels[i].animate.set_opacity(1) for i in range(len(rows))],
                               lag_ratio=0.3), run_time=3.2)
            gem = mono_chip("gemma3:latest", ROW, 26)
            q = Chip("What is the meaning of life?", ROW, font_size=26)
            chips = VGroup(gem, q).arrange(RIGHT, buff=0.4).move_to([0.8, 2.4, 0])
            at(b, b.at_word("Gemma") - 0.05)
            b.play(FadeIn(gem, shift=DOWN * 0.2), run_time=0.6)
            at(b, b.at_word("what") - 0.05)
            b.play(FadeIn(q, shift=DOWN * 0.2), run_time=0.7)
            at(b, b.at_word("life?") + 0.3)
            b.play(Indicate(q.label, color=HILITE), run_time=0.8)
            at(b, b.mark("fast"))
            b.play(LaggedStart(*[h.grow(ix[n], run_time=0.8) for n in ("Recursive", "Reflection", "ReAct")],
                               lag_ratio=0.25))
            at(b, b.at_word("Standard") + 0.9)
            b.play(h.grow(ix["Standard"], run_time=1.0))
            at(b, b.at_word("Chain") - 0.05)
            b.play(h.grow(ix["Chain of Thought"], run_time=1.0))
            at(b, b.mark("mid"))
            b.play(h.grow(ix["Consistency"], run_time=1.0))
            at(b, b.at_word("Tree") - 0.05)
            b.play(h.grow(ix["Tree of Thoughts"], run_time=1.2))
            at(b, b.mark("slow"))
            b.play(h.grow(ix["Least-to-Most"], run_time=0.9))
            at(b, b.at_word("Decomposed,") - 0.15)
            b.play(h.grow(ix["Decomposed"], run_time=0.6))

        # ------------------------------------------------------------ b02  calls
        order = ["Standard", "Chain of Thought", "Analogical", "Self-Consistency", "Debate",
                 "Self-Reflection", "Tree of Thoughts", "Socratic", "Refinement Loop", "Pipeline", "MCTS"]
        cdata = {n: (c, ub) for n, c, ub in CALLS}
        DIM = ManimColor(DOC).interpolate(ManimColor(BLACK), 0.55)
        crow = [(n, cdata[n][0], DIM if cdata[n][1] else DOC) for n in order]
        h2 = HBars(crow, vmax=45, bar_len=5.2, row_h=0.45, label_size=26, num_size=44,
                   fmt="{:.0f}", num_column=False)
        h2.move_to([0, -0.55, 0])
        ticks2 = VGroup()
        h2.axis.set_stroke(opacity=0)
        ticks2.set_opacity(0)
        title2 = T("LLM calls per query (derived from the code)", 36, INK).move_to([1.0, 2.4, 0])
        cidx = {n: i for i, n in enumerate(order)}
        marks = VGroup()
        for n in order:
            if cdata[n][1]:
                i = cidx[n]
                mk = Tx(r"\le", size=28, color=INK)
                mk.set_opacity(0)
                num, tr = h2.nums[i], h2.trackers[i]
                num.add_updater(lambda m, mk=mk: m.shift(RIGHT * (mk.width + 0.1)))
                mk.add_updater(lambda m, num=num, tr=tr: (m.next_to(num, LEFT, buff=0.1),
                                                          m.set_opacity(1.0 if tr.get_value() > 0.01 else 0.0)))
                marks.add(mk)
        ax2 = h2.axis.get_center()[0]
        cap = T("derived, not repo-reported", 26, MUTED).move_to([4.1, 1.25, 0])
        sw = Rectangle(width=0.5, height=0.22, stroke_width=0, fill_color=DIM, fill_opacity=0.95)
        lg_mk = Tx(r"\le", size=26, color=INK)
        lg_t = T("up to (upper bound)", 24, MUTED)
        legend = VGroup(sw, lg_mk, lg_t).arrange(RIGHT, buff=0.18).move_to([4.1, 0.65, 0])
        cap.set_opacity(0)
        legend.set_opacity(0)

        with self.beat("b02") as b:
            self.add(h2, ticks2, marks)
            b.play(FadeOut(VGroup(h, ticks, unit, chips)), Write(title2), run_time=0.9)
            self.remove(h)
            b.play(h2.axis.animate.set_stroke(opacity=1), run_time=0.5)
            b.play(LaggedStart(*[h2.labels[i].animate.set_opacity(1) for i in range(len(crow))],
                               lag_ratio=0.12), run_time=0.7)
            at(b, b.mark("calls"))
            b.play(h2.grow(cidx["Standard"], run_time=0.7), h2.grow(cidx["Chain of Thought"], run_time=0.7))
            at(b, 3.2)
            b.play(LaggedStart(*[h2.grow(cidx[n], run_time=0.7) for n in
                                 ("Analogical", "Self-Consistency", "Debate", "Self-Reflection")],
                               lag_ratio=0.25))
            at(b, b.at_word("Sixteen") - 0.05)
            b.play(h2.grow(cidx["Tree of Thoughts"], run_time=0.9), h2.grow(cidx["Socratic"], run_time=0.9))
            b.play(h2.grow(cidx["Refinement Loop"], run_time=0.8))
            at(b, b.at_word("Forty-one") - 0.05)
            b.play(h2.grow(cidx["MCTS"], run_time=1.2))
            at(b, b.at_word("And", 2) - 0.05)
            b.play(h2.grow(cidx["Pipeline"], run_time=1.2), legend.animate.set_opacity(1), run_time=1.2)
            at(b, b.at_word("Those") - 0.05)
            b.play(cap.animate.set_opacity(1), run_time=0.6)

        # ------------------------------------------------------------ b03  terminal
        term = Terminal(TERMINAL_LINES, title="benchmark_output.txt", font_size=22)
        if term.width > 12.2:
            term.scale_to_fit_width(12.2)
        term.move_to([0, -0.35, 0])
        term.line(8).set_color(HOT)
        for i in range(1, 9):
            term.line(i).set_opacity(0)
        mname = model_name("gemma3:270m", "tot", size=34).move_to([0, 2.3, 0])
        tag = T("3-gallon jug", 24, MUTED)

        with self.beat("b03") as b:
            b.play(FadeOut(VGroup(h2, ticks2, marks, title2, cap, legend)), FadeIn(term, shift=UP * 0.3),
                   run_time=0.9)
            self.remove(h2)
            at(b, b.at_word("small") - 0.05)
            b.play(FadeIn(mname, shift=DOWN * 0.2), run_time=0.7)
            at(b, b.at_word("with"))
            b.play(Indicate(term.line(0), color=HILITE), run_time=0.8)
            at(b, b.at_word("calls.") - 0.1)
            b.play(Indicate(mname, color=HILITE), run_time=0.8)
            at(b, b.mark("tiny"))
            b.play(LaggedStart(*[term.line(i).animate.set_opacity(1) for i in (1, 2, 3, 4)], lag_ratio=0.35),
                   run_time=1.8)
            at(b, b.at_word("zero.") - 0.9)
            b.play(LaggedStart(*[term.line(i).animate.set_opacity(1) for i in (5, 6, 7)], lag_ratio=0.3),
                   run_time=1.0)
            at(b, b.mark("wrong"))
            b.play(term.line(8).animate.set_opacity(1), run_time=0.7)
            tx = VGroup(*term.line(8)[-10:]).get_center()[0]
            tag.move_to([tx, term.panel.get_bottom()[1] - 0.4, 0])
            ptr = Arrow(tag.get_top(), [tx, term.line(8).get_bottom()[1] - 0.03, 0], buff=0.05,
                        color=MUTED, stroke_width=3, max_tip_length_to_length_ratio=0.4)
            tagg = VGroup(tag, ptr)
            b.play(FadeIn(tag, shift=UP * 0.15), GrowArrow(ptr), run_time=0.6)
            b.play(Indicate(tag, color=HOT), run_time=0.6)

        # ------------------------------------------------------------ b04  README
        quote = T("\u201cits logic limitations\nhighlight the importance\nof using larger models\u201d",
                  40, INK, slant=ITALIC, line_spacing=0.95)
        src = T("README.md", 26, MUTED)
        qcard = RoundedRectangle(corner_radius=0.25, width=quote.width + 1.6, height=quote.height + 1.5,
                                 stroke_color=MUTED, stroke_width=2, fill_color=PANEL, fill_opacity=1)
        qcard.move_to([0, 0.2, 0])
        quote.move_to(qcard).shift(UP * 0.2)
        src.move_to(qcard.get_bottom() + UP * 0.4).align_to(qcard, RIGHT).shift(LEFT * 0.5)
        qgroup = VGroup(qcard, quote, src)

        def panel(top, main, color, w=4.5):
            t1 = T(top, 28, MUTED)
            t2 = T(main, 44, color)
            inner = VGroup(t1, t2).arrange(DOWN, buff=0.2)
            if inner.width > w - 0.4:
                inner.scale_to_fit_width(w - 0.4)
            box = RoundedRectangle(corner_radius=0.18, width=w, height=1.9, stroke_color=color,
                                   stroke_width=3, fill_color=color, fill_opacity=0.07)
            inner.move_to(box)
            return VGroup(box, inner)
        p1 = panel("README example", "7 steps", DOC)
        p2 = panel("benchmark_output.txt", "2 lines", HOT)
        pp = VGroup(p1, p2).arrange(RIGHT, buff=0.4).move_to([0, -1.25, 0])

        with self.beat("b04") as b:
            b.play(FadeOut(VGroup(tag, ptr, mname, term)), run_time=0.5)
            self.remove(term)
            b.play(FadeIn(qcard, shift=UP * 0.3), run_time=0.9)
            at(b, b.at_word("says") - 0.2)
            b.play(FadeIn(src, shift=UP * 0.1), run_time=0.6)
            at(b, b.at_word("Its") + 0.1)
            b.play(Indicate(src, color=HILITE), run_time=0.8)
            at(b, b.mark("quote"))
            b.play(Write(quote), run_time=2.6)
            at(b, b.mark("tidy") - 0.1)
            b.play(qgroup.animate.scale(0.55).move_to([0, 1.55, 0]), run_time=0.8)
            b.play(FadeIn(p1, shift=UP * 0.25), run_time=0.7)
            at(b, b.at_word("seven-step") - 0.05)
            b.play(Indicate(p1[1][1], color=HILITE), run_time=0.7)
            at(b, b.at_word("raw") - 0.1)
            b.play(FadeIn(p2, shift=UP * 0.25), run_time=0.7)

        # ------------------------------------------------------------ b05  disagreements
        head = T("where the files disagree", HEADING, INK).move_to([0.8, 2.25, 0])
        pairs = [("16 (README, code)", "11 (notebook, docs page)"),
                 ("13 evaluated (README text)", "11 in the table"),
                 ("30 questions (README)", "50 per dataset (March JSON)")]
        ys = [1.15, -0.1, -1.35]
        left, mid, right = [], [], []
        for (a, c), y in zip(pairs, ys):
            ca = Chip(a, ROW, font_size=28)
            cb = Chip(c, ROW, font_size=28)
            bang = Chip("!", HILITE, filled=True, font_size=28)
            for ch in (ca, cb):
                if ch.width > 5.9:
                    ch.scale_to_fit_width(5.9)
            bang.move_to([0, y, 0])
            ca.move_to([-0.55 - ca.width / 2, y, 0])
            cb.move_to([0.55 + cb.width / 2, y, 0])
            left.append(ca); mid.append(bang); right.append(cb)

        with self.beat("b05") as b:
            b.play(FadeOut(VGroup(qgroup, p1, p2)), run_time=0.7)
            b.play(Write(head), run_time=1.1)
            for k, (t_a, t_b) in enumerate([(b.mark("count"), b.at_word("notebook") - 0.05),
                                            (b.mark("table"), b.at_word("table") - 0.05),
                                            (b.mark("size"), 14.0)]):
                at(b, t_a)
                b.play(FadeIn(left[k], shift=RIGHT * 0.3), FadeIn(mid[k], scale=1.5), run_time=0.6)
                at(b, t_b)
                b.play(FadeIn(right[k], shift=LEFT * 0.3), run_time=0.6)
            b.wait(max(0.0, b.remaining() - 0.9))
            b.play(FadeOut(*self.mobjects), run_time=min(0.8, max(0.3, b.remaining())))

import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *
from scenes._shared import *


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


def line_of(cells_row, a=0, b=None):
    return VGroup(*[g for g in cells_row[a:b] if g is not None])


def hide(g):
    g.set_opacity(0)
    return g


def reveal(g, alpha=1.0):
    return LaggedStart(*[m.animate.set_opacity(alpha) for m in g], lag_ratio=0.12)


def tool_card(title, w=3.8, h=3.3):
    box = panel(w, h, GRAPH, PANEL)
    ttl = Mono(title, 28, GRAPH).move_to(box.get_top() + DOWN * 0.45)
    rule = Line(box.get_left() + RIGHT * 0.25 + DOWN * 0.0, box.get_right() + LEFT * 0.25, stroke_width=1.5, color=FAINT)
    rule.set_y(ttl.get_bottom()[1] - 0.18)
    g = VGroup(box, ttl, rule)
    g.box, g.ttl = box, ttl
    return g


def card_line(card, text, k, color=INK):
    t = T(text, 26, color)
    t.move_to([card.box.get_left()[0] + 0.3 + t.width / 2, card.ttl.get_bottom()[1] - 0.62 - 0.52 * k, 0])
    return t


class S12_ToolsAndCode(NarratedScene):
    def construct(self):
        header = SectionHeader("Part 2 · Tools", "ReAct, Recursive")

        # ============================================================ b01
        title = VGroup(T("Re", 72, ROW), T("Act", 72, HILITE)).arrange(RIGHT, buff=0.04).move_to([0, 0.5, 0])
        reason = T("Reason + Act", BODY, MUTED).next_to(title, DOWN, buff=0.35)
        tool_names = ["web_search[query]", "calculate[expression]", "search[query]"]
        chips = VGroup(*[mchip(n, GRAPH, 24) for n in tool_names]).arrange(RIGHT, buff=0.25).move_to([0, 2.3, 0])

        L0 = "Thought: I need to check current information."
        L1 = "Action: web_search[current CEO of Google]"
        L2 = "Observation: [1] Sundar Pichai - Wikipedia: ..."
        txt, cells = mono_block([L0, L1, L2], 24, INK, line_spacing=2.0)
        pan = panel(txt.width + 0.7, txt.height + 0.7)
        txt.move_to(pan)
        cyc = VGroup(pan, txt)
        cyc.move_to([0, 0.5, 0])
        for ch in cells[0][:8]:
            ch.set_color(MUTED)
        line_of(cells[1]).set_color(HILITE)
        line_of(cells[2], 0, 12).set_color(HOT)
        line_of(cells[2], 13).set_color(PROJ)
        # ghost sentence the model would invent after "Observation:"
        gtxt, gcells = mono_block(["x", "y", "Observation: the CEO is Larry Page."], 24, MUTED, line_spacing=2.0)
        gtxt.shift(cells[2][0].get_center() - gcells[2][0].get_center())
        ghost = line_of(gcells[2], 13)
        hide(txt)
        hide(gtxt)

        with self.beat("b01") as b:
            b.play(FadeIn(header), Write(title), run_time=0.9)
            b.wait(b.until_word("act"))
            b.play(FadeIn(reason, shift=UP * 0.2), run_time=0.6)
            b.wait(b.until_word("three"))
            b.play(FadeOut(title, shift=UP * 0.3), FadeOut(reason, shift=UP * 0.3), run_time=0.4)
            for i, w in enumerate(["web", "calculate", "search"]):
                b.wait(b.until_word(w, 2 if w == "search" else 1))
                b.play(FadeIn(chips[i], shift=DOWN * 0.25), run_time=0.5)
            self.add(txt, gtxt)
            b.wait_until("step")
            b.play(FadeIn(pan), run_time=0.4)
            b.wait(b.until_word("thought"))
            b.play(reveal(line_of(cells[0])), run_time=0.9)
            b.wait(b.until_word("action,"))
            b.play(reveal(line_of(cells[1])), run_time=0.9)
            b.wait(b.until_word("square"))
            b.play(Indicate(line_of(cells[1], 18), color=HILITE), run_time=0.7)

        # ============================================================ b02
        with self.beat("b02") as b:
            b.play(FadeOut(chips), run_time=0.7)
            obs_word = line_of(cells[2], 0, 12)
            b.play(reveal(obs_word), run_time=0.5)
            b.play(reveal(ghost, 0.5), run_time=0.7)
            colon_x = cells[2][11].get_right()[0] + 0.1
            y_top = cells[2][0].get_center()[1] + 0.32
            y_bot = pan.get_bottom()[1] - 0.25
            cut = Line([colon_x, y_top, 0], [colon_x, y_bot, 0], color=HOT, stroke_width=7)
            stop_lab = Mono('stop=["Observation:"]', 26, HOT).move_to([colon_x + 0.2, y_bot - 0.4, 0])
            stop_lab.set_x(max(stop_lab.get_x(), -6.6 + stop_lab.width / 2 + 0.3))
            b.wait_until("stop")
            b.play(Create(cut), run_time=0.25)
            b.play(Flash(cut.get_center(), color=HOT, line_length=0.3, flash_radius=0.45), run_time=0.4)
            b.play(FadeOut(ghost, shift=RIGHT * 0.5), FadeIn(stop_lab, shift=DOWN * 0.2), run_time=0.7)
            b.wait(b.until_word("invent"))
            b.play(Indicate(stop_lab, color=HOT), run_time=0.8)

            y1, y2 = cells[1][0].get_center()[1], cells[2][0].get_center()[1]
            x1 = cells[1][-1].get_right()[0] + 0.15
            xr = pan.get_right()[0] + 0.5
            box = RoundedRectangle(corner_radius=0.15, width=3.4, height=0.95, stroke_color=GRAPH, stroke_width=3,
                                   fill_color=GRAPH, fill_opacity=0.12).move_to([1.8, pan.get_bottom()[1] - 1.5, 0])
            blab = T("agent runs tool", 28, INK).move_to(box)
            yb = box.get_center()[1]
            a1 = VGroup(Line([x1, y1, 0], [xr, y1, 0], color=GRAPH, stroke_width=4),
                        Line([xr, y1, 0], [xr, yb, 0], color=GRAPH, stroke_width=4),
                        Arrow([xr, yb, 0], box.get_right() + RIGHT * 0.05, buff=0, color=GRAPH, stroke_width=4,
                              max_tip_length_to_length_ratio=0.4))
            a2 = Arrow(box.get_top(), [box.get_x(), y2 - 0.25, 0], buff=0, color=PROJ, stroke_width=4,
                       max_tip_length_to_length_ratio=0.3)
            xl = pan.get_left()[0] - 0.45
            yt0, yo = cells[0][0].get_center()[1], cells[2][0].get_center()[1]
            p_a = Line([pan.get_left()[0], yo, 0], [xl, yo, 0], color=GRAPH, stroke_width=4)
            p_c = Line([xl, yo, 0], [xl, yt0, 0], color=GRAPH, stroke_width=4)
            p_d = Arrow([xl, yt0, 0], [pan.get_left()[0] + 0.02, yt0, 0],
                        buff=0, color=GRAPH, stroke_width=4, max_tip_length_to_length_ratio=0.5)
            loop = VGroup(p_a, p_c, p_d)
            b.wait_until("tool")
            b.play(FadeIn(box, scale=0.8), FadeIn(blab, scale=0.8), Create(a1), run_time=0.7)
            b.wait(b.until_word("appends"))
            b.play(Create(a2), reveal(line_of(cells[2], 13)), obs_word.animate.set_color(PROJ), run_time=0.9)
            b.play(LaggedStart(*[Create(m) for m in loop], lag_ratio=0.5), run_time=min(0.9, max(0.5, b.remaining() - 0.2)))
            cycle_parts = [pan, txt, cut, stop_lab, box, blab, a1, a2, loop]

        # ============================================================ b03
        strip_chips = [Chip("Thought", GRAPH, False, 24), Chip("Action", GRAPH, False, 24),
                       Chip("Observation", PROJ, False, 24)]
        strip = VGroup(*strip_chips).arrange(RIGHT, buff=0.7).move_to([0, 2.3, 0])
        s_arrows = VGroup(*[Arrow(strip_chips[i].get_right(), strip_chips[i + 1].get_left(), buff=0.08, color=GRAPH,
                                  stroke_width=3, max_tip_length_to_length_ratio=0.35) for i in range(2)])
        s_back = CurvedArrow(strip_chips[2].get_bottom() + DOWN * 0.02, strip_chips[0].get_bottom() + DOWN * 0.02,
                             angle=-TAU / 7, color=GRAPH, stroke_width=3)
        strip_all = VGroup(strip, s_arrows, s_back)

        cards = VGroup(tool_card("calculate"), tool_card("web_search"), tool_card("search")).arrange(RIGHT, buff=0.25).move_to([0, -0.45, 0])
        c_lines = {
            "calc": [card_line(cards[0], "no eval", 0, HOT), card_line(cards[0], "AST walk", 1),
                     card_line(cards[0], "abs round min max", 2), card_line(cards[0], "500 chars", 3)],
            "web": [card_line(cards[1], "DuckDuckGo HTML", 0), card_line(cards[1], "top 2 snippets", 1)],
            "wiki": [card_line(cards[2], "Wikipedia API", 0), card_line(cards[2], "fallback dict", 1)],
        }

        with self.beat("b03") as b:
            b.play(FadeOut(VGroup(*cycle_parts), scale=0.3, target_position=strip.get_center()),
                   FadeIn(strip_all, shift=UP * 0.2), run_time=0.7)
            b.play(LaggedStart(*[FadeIn(c, shift=UP * 0.3) for c in cards], lag_ratio=0.3), run_time=0.7)
            b.wait_until("calc")
            b.play(FadeIn(c_lines["calc"][0], shift=RIGHT * 0.2), run_time=0.4)
            for k, w in [(1, "walks"), (2, "arithmetic"), (3, "five")]:
                b.wait(b.until_word(w))
                b.play(FadeIn(c_lines["calc"][k], shift=RIGHT * 0.2), run_time=0.4)
            b.wait_until("web")
            b.play(Indicate(cards[1].ttl, color=HILITE), FadeIn(c_lines["web"][0], shift=RIGHT * 0.2), run_time=0.6)
            b.wait(b.until_word("top"))
            b.play(FadeIn(c_lines["web"][1], shift=RIGHT * 0.2), run_time=0.4)
            b.wait_until("wiki")
            b.play(Indicate(cards[2].ttl, color=HILITE), FadeIn(c_lines["wiki"][0], shift=RIGHT * 0.2), run_time=0.6)
            b.wait(b.until_word("fallback"))
            b.play(FadeIn(c_lines["wiki"][1], shift=RIGHT * 0.2), run_time=0.4)

        # ============================================================ b04
        T_LINES = [
            "--- Step 1 ---",
            "Agent: Action: web_search[current CEO of Google]",
            "Running web_search...",
            "Observation: [1] Sundar Pichai - Wikipedia: Pichai ...",
            "--- Step 2 ---",
            "Running tool...",
            "Observation: Unknown tool",
            "--- Step 3 ---",
            "Running tool...",
            "Observation: Unknown tool",
        ]
        term = Terminal(T_LINES, title="benchmark_output.txt", font_size=22).move_to([0, -0.3, 0])
        term.line(3).set_color(PROJ)
        term.line(6).set_color(HOT)
        term.line(9).set_color(HOT)
        hide(term.text)
        dots = VGroup(*[Circle(radius=0.17, stroke_color=FAINT, stroke_width=3) for _ in range(5)]).arrange(RIGHT, buff=0.22)
        dots_lab = T("max 5 steps", 24, MUTED)
        dots_g = VGroup(dots_lab, dots).arrange(RIGHT, buff=0.4).move_to([3.0, 2.7, 0])

        with self.beat("b04") as b:
            b.play(FadeOut(VGroup(cards, *[m for v in c_lines.values() for m in v], strip_all)), run_time=0.5)
            b.play(FadeIn(dots_lab), LaggedStart(*[Create(d) for d in dots], lag_ratio=0.25), run_time=1.0)
            b.wait(b.until_word("raw"))
            b.play(FadeIn(term, shift=UP * 0.3), run_time=0.7)
            b.wait_until("one")
            b.play(reveal(term.line(0)), dots[0].animate.set_stroke(PROJ, 4).set_fill(PROJ, 0.9), run_time=0.5)
            b.play(reveal(term.line(1)), run_time=0.7)
            b.play(reveal(term.line(2)), run_time=0.5)
            b.wait(b.until_word("returned"))
            b.play(reveal(term.line(3)), run_time=0.9)
            b.wait(b.until_word("sundar"))
            sund = VGroup(*[g for g in term._cells[3][17:30] if g is not None])
            b.play(Indicate(sund, color=HILITE), run_time=0.7)
            b.wait_until("two")
            b.play(reveal(term.line(4)), reveal(term.line(5)), dots[1].animate.set_stroke(HOT, 4).set_fill(HOT, 0.9), run_time=0.6)
            b.wait(b.until_word("three"))
            b.play(reveal(term.line(7)), reveal(term.line(8)), dots[2].animate.set_stroke(HOT, 4).set_fill(HOT, 0.9), run_time=0.6)
            b.wait(max(0.0, min(b.until_word("unknown"), b.remaining() - 0.6)))
            b.play(*[m.animate.set_opacity(1) for m in (term.line(6), term.line(9))], run_time=0.4)

        # ============================================================ b05
        code = CodeBlock(["answer = sub_llm(INPUT)", "FINAL_ANSWER = answer"], lang="python", font_size=30,
                         title="what the model writes").move_to([-3.5, 0.3, 0])
        env_lines = ["__builtins__ = {}", "INPUT = query", "sub_llm(prompt)"]
        etxt, ecells = mono_block(env_lines, 26, GRAPH, line_spacing=1.5)
        epan = panel(etxt.width + 0.7, etxt.height + 0.7, GRAPH, "#0B0B0B")
        etxt.move_to(epan)
        env = VGroup(epan, etxt).move_to([4.1, 0.3, 0])
        env_title = T("env", 26, MUTED).next_to(epan, UP, buff=0.12, aligned_edge=LEFT)
        hide(etxt)
        link = Arrow(code.panel.get_right() + RIGHT * 0.1, epan.get_left() + LEFT * 0.1, buff=0, color=GRAPH, stroke_width=4)
        hl = code.highlight(1)
        hl.set_z_index(1)
        done = Chip("done", PROJ, True, 26).next_to(code, DOWN, buff=0.5)
        c8 = Chip("max 8 steps", HOT, False, 26)
        c30 = Chip("30 s", HOT, False, 26)
        limits = VGroup(c8, c30).arrange(RIGHT, buff=0.35).next_to(epan, DOWN, buff=0.5).set_x(4.1)
        end_motto = motto("Let the model write. Let the agent run.")

        with self.beat("b05", tail=0.2) as b:
            b.play(FadeOut(term), FadeOut(dots_g), run_time=0.5)
            b.play(FadeIn(code, shift=UP * 0.3), run_time=0.8)
            b.wait_until("code")
            b.play(FadeIn(epan), FadeIn(env_title), run_time=0.5)
            self.add(etxt)
            b.wait(b.until_word("runs"))
            b.play(Create(link), run_time=0.6)
            b.wait(b.until_word("builtins"))
            b.play(reveal(line_of(ecells[0])), run_time=0.7)
            b.wait(b.until_word("input,"))
            b.play(reveal(line_of(ecells[1])), run_time=0.6)
            b.wait(b.until_word("sub"))
            b.play(reveal(line_of(ecells[2])), run_time=0.7)
            b.wait_until("final")
            b.play(FadeIn(hl), Indicate(code.line(1), color=HILITE), FadeIn(done, shift=UP * 0.2), run_time=0.8)
            b.wait(b.until_word("eight"))
            b.play(FadeIn(c8, shift=UP * 0.2), run_time=0.5)
            b.wait(b.until_word("thirty"))
            b.play(FadeIn(c30, shift=UP * 0.2), run_time=0.5)
            b.wait_until("motto")
            b.play(FadeOut(*[m for m in self.mobjects]), run_time=0.5)
            b.play(Write(end_motto), run_time=1.0)
            b.wait(max(0.0, b.remaining() - 0.55))
            b.play(FadeOut(end_motto), run_time=0.5)

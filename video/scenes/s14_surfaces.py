import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *
from scenes._shared import *
from script import ARENA_SECONDS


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


def hide(g):
    g.set_opacity(0)
    return g


def reveal(g, alpha=1.0):
    return LaggedStart(*[m.animate.set_opacity(alpha) for m in g], lag_ratio=0.12)


def line_of(cells_row, a=0, b=None):
    return VGroup(*[g for g in cells_row[a:b] if g is not None])


def tile(label, w=2.9, h=1.0, size=28):
    box = RoundedRectangle(corner_radius=0.14, width=w, height=h, stroke_color=GRAPH, stroke_width=3,
                           fill_color=GRAPH, fill_opacity=0.1)
    lab = T(label, size, INK).move_to(box)
    g = VGroup(box, lab)
    g.box, g.lab = box, lab
    return g


SECONDS = {"recursive": 0.84, "reflection": 8.26, "react": 8.54, "standard": 9.75, "cot": 10.21,
           "consistency": 23.61, "tot": 32.82, "least_to_most": 67.33, "decomposed": 97.29,
           # illustrative speeds for the strategies the arena table does not list
           "refinement": 14.0, "complex_refinement": 45.0, "debate": 30.0, "mcts": 55.0,
           "analogical": 12.0, "socratic": 18.0, "meta": 11.0}
AGENT_IDS = ["standard", "cot", "tot", "react", "recursive", "reflection", "consistency", "decomposed",
             "least_to_most", "refinement", "complex_refinement", "debate", "mcts", "analogical", "socratic", "meta"]


class S14_Surfaces(NarratedScene):
    def construct(self):
        header = SectionHeader("Part 3 · Surfaces", "Gateway, CLI, TUI")

        # ============================================================ b01
        CURL = ["$ agent-reasoning-server --port 8080", " ",
                "$ curl http://localhost:8080/api/generate -d '{",
                '  "model": "gemma3:270m+cot",',
                '  "prompt": "Why is the sky blue?"',
                "}'"]
        term = Terminal(CURL, title="shell", font_size=24).move_to([0, -0.9, 0])
        hide(term.text)
        cot_i = CURL[3].index("+cot")
        port_i = CURL[0].index("8080")
        client = Chip("any Ollama client", ROW, False, 28).move_to([-4.2, 2.05, 0])
        mname = model_name("gemma3:270m", "cot", 44).move_to([3.2, 2.05, 0])
        req = Arrow(client.get_right() + RIGHT * 0.1, mname.get_left() + LEFT * 0.25, buff=0, color=ROW, stroke_width=4,
                    max_tip_length_to_length_ratio=0.15)
        port_lab = Mono(":8080", 28, HILITE).next_to(req, UP, buff=0.1)

        with self.beat("b01") as b:
            b.play(FadeIn(header), FadeIn(term, shift=UP * 0.3), run_time=0.9)
            b.wait_until("serve")
            b.play(reveal(term.line(0)), run_time=1.2)
            b.wait(b.until_word("point"))
            b.play(FadeIn(client, shift=RIGHT * 0.3), run_time=0.6)
            b.wait(b.until_word("port"))
            b.play(Indicate(VGroup(*[g for g in term._cells[0][port_i:port_i + 4] if g]), color=HILITE),
                   Create(req), FadeIn(port_lab, shift=DOWN * 0.15), run_time=0.8)
            b.wait(b.until_word("put"))
            b.play(FadeIn(mname.base), run_time=0.5)
            b.wait(b.until_word("plus"))
            b.play(FadeIn(mname.plus, scale=1.5), run_time=0.4)
            b.wait(b.until_word("strategy"))
            b.play(FadeIn(mname.tag, shift=LEFT * 0.2), run_time=0.5)
            b.wait_until("curl")
            b.play(reveal(term.line(2)), reveal(term.line(3)), reveal(term.line(4)), reveal(term.line(5)), run_time=0.8)
            plus = VGroup(*[g for g in term._cells[3][cot_i:cot_i + 4] if g])
            rect = SurroundingRectangle(plus, color=GRAPH, buff=0.06, stroke_width=3)
            b.play(plus.animate.set_color(GRAPH), Create(rect), run_time=0.4)

        # ============================================================ b02
        tab = RowTable(["endpoint", "what"],
                       [["/api/generate", "stream text"], ["/api/tags", "model+strategy list"],
                        ["/api/agents", "agents + metadata"], ["/api/generate_structured", "stream events"],
                        ["/api/debug/*", "step through calls"]], font_size=26).move_to([0, -0.3, 0])
        base = VGroup(tab.frame, tab.rules, *tab.header_cells)
        lock_body = RoundedRectangle(corner_radius=0.08, width=0.8, height=0.6, stroke_color=HOT, stroke_width=4,
                                     fill_color=HOT, fill_opacity=0.18)
        lock_arc = Arc(radius=0.27, start_angle=0, angle=PI, stroke_color=HOT, stroke_width=4)
        lock_arc.move_to(lock_body.get_top() + UP * 0.0, aligned_edge=DOWN)
        lock_key = Dot(radius=0.07, color=HOT).move_to(lock_body)
        lock = VGroup(lock_arc, lock_body, lock_key).scale(1.4).move_to([4.4, 1.3, 0])
        loop_chip = mchip("127.0.0.1", HOT, 28).move_to([4.4, -0.1, 0])
        cap1 = Mono("unauthenticated;", 24, MUTED)
        cap2 = Mono("recursive runs Python", 24, MUTED)
        caps = VGroup(cap1, cap2).arrange(DOWN, buff=0.14).move_to([4.2, -1.4, 0])

        with self.beat("b02") as b:
            b.play(FadeOut(VGroup(client, mname, req, port_lab, rect, term)), FadeIn(base), run_time=0.6)
            b.play(FadeIn(tab.row(0)), run_time=0.4)
            b.play(FadeIn(tab.row(1)), run_time=0.4)
            b.wait(b.until_word("agents"))
            b.play(FadeIn(tab.row(2)), run_time=0.5)
            b.wait(b.until_word("descriptions,"))
            b.play(Indicate(tab.cell(2, 1), color=HILITE), run_time=0.7)
            b.wait(b.until_word("send"))
            b.play(Indicate(tab.cell(0, 1), color=HILITE), run_time=0.6)
            b.wait(b.until_word("structured"))
            b.play(FadeIn(tab.row(3)), run_time=0.5)
            b.wait(b.until_word("events"))
            b.play(Indicate(tab.cell(3, 1), color=HILITE), run_time=0.7)
            b.wait(b.until_word("text,"))
            b.play(Indicate(tab.cell(0, 1), color=HILITE), run_time=0.6)
            b.wait(b.until_word("debug"))
            b.play(FadeIn(tab.row(4)), run_time=0.5)
            b.wait(b.until_word("stepping."))
            b.play(Indicate(tab.cell(4, 1), color=HILITE), run_time=0.7)
            b.wait_until("loop")
            b.play(tab.animate.shift(LEFT * 2.1), run_time=0.7)
            b.wait(b.until_word("loopback"))
            b.play(FadeIn(loop_chip, shift=LEFT * 0.3), run_time=0.6)
            b.wait(b.until_word("no"))
            b.play(Create(lock), run_time=0.7)
            b.wait(b.until_word("authentication,"))
            b.play(FadeIn(cap1, shift=UP * 0.15), run_time=0.5)
            b.wait(b.until_word("recursive"))
            b.play(FadeIn(cap2, shift=UP * 0.15), run_time=0.6)
            b.play(Indicate(cap2, color=HOT), run_time=0.7)

        # ============================================================ b03
        items = [("Standard Agent", "Direct generation"), ("Chain of Thought (CoT)", "Step-by-step reasoning"),
                 ("Tree of Thoughts (ToT)", "Branching exploration"), ("ReAct (Tools + Web)", "Reason + Act"),
                 ("...", None), ("HEAD-TO-HEAD: Compare Two Agents", None), ("ARENA: Run All Compare", None),
                 ("BENCHMARKS: Performance Testing", None)]
        mlines = [a + (f" - {d}" if d else "") for a, d in items]
        mtxt, mcells = mono_block(mlines, 24, INK, line_spacing=1.25)
        for i, (a, d) in enumerate(items):
            if d:
                line_of(mcells[i], len(a)).set_color(MUTED)
            if a == "...":
                line_of(mcells[i]).set_color(MUTED)
        mpan = panel(mtxt.width + 1.2, mtxt.height + 0.6)
        mtxt.move_to(mpan).shift(RIGHT * 0.25)
        menu = VGroup(mpan, mtxt).move_to([0.2, 0.15, 0])
        row_y = lambda i: mcells[i][0].get_center()[1]
        left_x = mpan.get_left()[0] + 0.45
        sel = Mono(">", 28, PROJ).move_to([left_x, row_y(0), 0])
        mline = "TTFT · total · tokens/s"
        metr_t, metr_c = mono_block([mline], 26, MUTED)
        metr_pan = panel(metr_t.width + 0.7, 0.8, MUTED, "#0B0B0B")
        metr_t.move_to(metr_pan)
        metrics = VGroup(metr_pan, metr_t).move_to([0.2, -2.75, 0])
        hide(metr_t)

        def sel_to(i, color=PROJ):
            return sel.animate.move_to([left_x, row_y(i), 0]).set_color(color)

        with self.beat("b03") as b:
            b.play(FadeOut(VGroup(tab, loop_chip, lock, cap1, cap2)), run_time=0.5)
            b.play(FadeIn(menu, shift=UP * 0.2), FadeIn(sel), run_time=0.8)
            b.wait(b.until_word("pick"))
            b.play(sel_to(1), run_time=0.4)
            b.wait(b.until_word("agent"))
            b.play(sel_to(2), run_time=0.4)
            b.wait(b.until_word("chat."))
            b.play(sel_to(3), run_time=0.4)
            b.wait_until("metrics")
            b.play(FadeIn(metr_pan), run_time=0.4)
            self.add(metr_t)
            b.play(reveal(line_of(metr_c[0])), run_time=0.8)
            for a, e, w in [(0, 4, "first"), (7, 12, "total"), (15, 23, "tokens")]:
                b.wait(b.until_word(w))
                b.play(Indicate(line_of(metr_c[0], a, e), color=HILITE), run_time=0.6)
            b.wait_until("arena")
            b.play(sel_to(6, HILITE), line_of(mcells[6]).animate.set_color(HILITE), run_time=0.5)
            b.wait_until("duel")
            b.play(sel_to(5, HILITE), line_of(mcells[6]).animate.set_color(INK), line_of(mcells[5]).animate.set_color(HILITE),
                   run_time=0.5)

        # ============================================================ b04
        go = T("Go · Bubble Tea · Lipgloss", 44, MUTED).move_to([0, 1.9, 0])
        names = ["Chat", "Arena", "Duel", "Debugger", "Benchmarks", "Sessions", "Agent Guide"]
        tiles = [tile(n) for n in names]
        pos = [[-4.5, 0.5], [-1.5, 0.5], [1.5, 0.5], [4.5, 0.5], [-3.0, -0.8], [0.0, -0.8], [3.0, -0.8]]
        for t, p in zip(tiles, pos):
            t.move_to([p[0], p[1], 0])
        word_of = ["chat,", "arena,", "duel,", "debugger,", "benchmarks,", "sessions,", "agent"]
        col_pos = [[-5.15, 2.0 - 0.74 * i, 0] for i in range(7)]

        # mini diagrams
        def mini_tree(cx, cy):
            root = thought_node("", 0.13).move_to([cx, cy + 0.8, 0])
            mids = [thought_node("", 0.13).move_to([cx + dx, cy + 0.1, 0]) for dx in (-0.75, 0.75)]
            leaves = [thought_node("", 0.13).move_to([cx + dx, cy - 0.6, 0]) for dx in (-1.15, -0.35, 0.35, 1.15)]
            best = [root, mids[1], leaves[3]]
            for n in best:
                n.circle.set_stroke(HILITE)
            edges = [connect(root, mids[0]), connect(root, mids[1], HILITE), connect(mids[0], leaves[0]),
                     connect(mids[0], leaves[1]), connect(mids[1], leaves[2]), connect(mids[1], leaves[3], HILITE)]
            return VGroup(root, *mids, *leaves), VGroup(*edges)

        def mini_lanes(cx, cy):
            lanes = VGroup(Line([cx - 1.4, cy + 0.45, 0], [cx + 1.4, cy + 0.45, 0], color=FAINT, stroke_width=2),
                           Line([cx - 1.4, cy - 0.45, 0], [cx + 1.4, cy - 0.45, 0], color=FAINT, stroke_width=2))
            xs = [cx - 1.05, cx - 0.35, cx + 0.35, cx + 1.05]
            blocks, arrows = [], []
            for k, x in enumerate(xs):
                top = k % 2 == 0
                blk = RoundedRectangle(corner_radius=0.1, width=0.42, height=0.28, stroke_width=0,
                                       fill_color=DOC if top else GRAPH, fill_opacity=1).move_to([x, cy + (0.45 if top else -0.45), 0])
                blocks.append(blk)
            for a, c in zip(blocks[:-1], blocks[1:]):
                arrows.append(Arrow(a.get_center(), c.get_center(), buff=0.22, color=MUTED, stroke_width=2.5,
                                    max_tip_length_to_length_ratio=0.35))
            return lanes, VGroup(*blocks), VGroup(*arrows)

        def mini_votes(cx, cy):
            lens, cols, ids = [2.0, 0.9, 0.5], [PROJ, MUTED, MUTED], "ABC"
            g = VGroup()
            for k in range(3):
                y = cy + 0.5 - 0.5 * k
                lab = T(ids[k], 22, INK).move_to([cx - 1.3, y, 0])
                bar = Rectangle(width=lens[k], height=0.28, stroke_width=0, fill_color=cols[k], fill_opacity=0.9)
                bar.move_to([cx - 1.0 + lens[k] / 2, y, 0])
                g.add(lab, bar)
            return g

        cy = 0.0
        tree_n, tree_e = mini_tree(-4.2, cy)
        lanes, lblocks, larrows = mini_lanes(0.0, cy)
        votes = mini_votes(4.2, cy)
        for grp_, cx_ in ((VGroup(tree_n, tree_e), -4.2), (VGroup(lanes, lblocks, larrows), 0.0), (votes, 4.2)):
            grp_.scale(1.35, about_point=[cx_, cy, 0])
        lab_tree = Mono("tot", 28, GRAPH).move_to([-4.2, -1.95, 0])
        lab_react = Mono("react", 28, GRAPH).move_to([0.0, -1.95, 0])
        lab_vote = Mono("consistency", 28, GRAPH).move_to([4.2, -1.95, 0])
        vkey = mchip("v", GRAPH, 36).move_to([1.0, 2.2, 0])
        press = T("press", 36, MUTED).next_to(vkey, LEFT, buff=0.3)

        with self.beat("b04") as b:
            b.play(FadeOut(menu), FadeOut(sel), FadeOut(metrics), run_time=0.5)
            b.play(Write(go), run_time=1.2)
            for t in tiles:
                t.lab.set_opacity(0)
            b.wait(b.until_word("go,"))
            b.play(Indicate(go, color=HILITE), run_time=0.8)
            b.wait(b.until_word("bubble"))
            b.play(Indicate(go, color=HILITE), run_time=0.7)
            b.wait(b.until_word("tea."))
            b.play(LaggedStart(*[FadeIn(t, shift=UP * 0.2) for t in tiles], lag_ratio=0.1), run_time=0.8)
            b.wait_until("views")
            for t, w in zip(tiles, word_of):
                b.wait(b.until_word(w))
                b.play(t.lab.animate.set_opacity(1), run_time=0.3)
            b.wait_until("viz")
            b.play(FadeOut(go), FadeOut(VGroup(*tiles)), FadeIn(press), FadeIn(vkey, scale=1.4), run_time=0.6)
            b.wait(b.until_word("trees"))
            b.play(LaggedStart(*[FadeIn(n, scale=0.5) for n in tree_n], lag_ratio=0.1), Create(tree_e),
                   FadeIn(lab_tree, shift=UP * 0.15), run_time=1.0)
            b.wait(b.until_word("swimlanes"))
            b.play(Create(lanes), LaggedStart(*[FadeIn(m, scale=0.6) for m in lblocks], lag_ratio=0.25),
                   FadeIn(larrows), FadeIn(lab_react, shift=UP * 0.15), run_time=1.1)
            b.wait(b.until_word("tallies"))
            b.play(FadeIn(votes, shift=RIGHT * 0.2), FadeIn(lab_vote, shift=UP * 0.15), run_time=0.9)

        # ============================================================ b05
        keys = VGroup(*[mchip(t, GRAPH, 28) for t in ("n step", "b back", "c continue", "i inspect")]).arrange(RIGHT, buff=0.3)
        keys.move_to([0, 1.0, 0])
        pills = VGroup(*[call_pill(f"call {i + 1}", 28) for i in range(4)]).arrange(RIGHT, buff=1.1).move_to([0, -1.0, 0])
        mid_x = (pills[0].get_right()[0] + pills[1].get_left()[0]) / 2
        pause = VGroup(*[Rectangle(width=0.1, height=0.4, stroke_width=0, fill_color=HILITE, fill_opacity=1) for _ in range(2)]
                       ).arrange(RIGHT, buff=0.1).move_to([mid_x, -1.0, 0])
        link_ar = VGroup(*[Line(pills[i].get_right(), pills[i + 1].get_left(), color=FAINT, stroke_width=2) for i in range(3)])
        link_ar.set_z_index(-1)
        marker = Triangle(color=HILITE, fill_opacity=1, stroke_width=0).scale(0.14).move_to(pills[0].get_bottom() + DOWN * 0.3)

        def mk_to(i):
            return marker.animate.move_to(pills[i].get_bottom() + DOWN * 0.3)

        CW, CH, GAP = 3.2, 1.05, 0.08
        cells_g, fills, trackers = [], [], []
        for k, aid in enumerate(AGENT_IDS):
            r, c = divmod(k, 4)
            cx = -1.5 * (CW + GAP) + c * (CW + GAP)
            cy_ = 1.95 - r * (CH + 0.15)
            box = RoundedRectangle(corner_radius=0.1, width=CW, height=CH, stroke_color=GRAPH, stroke_width=2,
                                   fill_color=PANEL, fill_opacity=1).move_to([cx, cy_, 0])
            lab = Mono(aid, 20, INK).move_to([cx, cy_ + 0.22, 0])
            bw = CW - 0.3
            track = Rectangle(width=bw, height=0.14, stroke_width=0, fill_color=FAINT, fill_opacity=1).move_to([cx, cy_ - 0.26, 0])
            tr = ValueTracker(0)
            fill = Rectangle(width=0.001, height=0.14, stroke_width=0, fill_color=GRAPH, fill_opacity=1)
            fill.move_to(track.get_left() + RIGHT * 0.0005)

            def upd(m, tr=tr, track=track, bw=bw):
                v = tr.get_value()
                m.stretch_to_fit_width(max(v * bw, 0.001))
                m.move_to(track.get_left() + RIGHT * m.width / 2)
                m.set_fill(PROJ if v >= 0.999 else GRAPH, opacity=1 if v > 0.001 else 0)
            fill.add_updater(upd)
            cells_g.append(VGroup(box, lab, track))
            fills.append(fill)
            trackers.append(tr)
        grid_all = VGroup(*cells_g)
        order = sorted(range(16), key=lambda k: SECONDS[AGENT_IDS[k]])
        race_t = [0.4 + 0.7 * (SECONDS[a] / 97.29) ** 0.5 for a in AGENT_IDS]
        lb_lab = T("leaderboard", 28, MUTED)
        top3 = [mchip(f"{i + 1}  {AGENT_IDS[order[i]]}", PROJ if i == 0 else GRAPH, 26) for i in range(3)]
        lb = VGroup(lb_lab, *top3).arrange(RIGHT, buff=0.35).move_to([0, -2.85, 0])

        with self.beat("b05", tail=0.25) as b:
            b.play(FadeOut(VGroup(tree_n, tree_e, lanes, lblocks, larrows, votes, lab_tree, lab_react, lab_vote,
                                  vkey, press)), run_time=0.5)
            b.play(LaggedStart(*[FadeIn(p, shift=UP * 0.2) for p in pills], lag_ratio=0.2), FadeIn(link_ar), run_time=0.8)
            b.wait(b.until_word("pauses"))
            b.play(FadeIn(pause, scale=1.5), FadeIn(marker), run_time=0.4)
            b.wait(b.until_word("between"))
            b.play(LaggedStart(*[FadeIn(k, shift=DOWN * 0.2) for k in keys], lag_ratio=0.25), run_time=1.2)
            b.wait(b.until_word("forward,"))
            b.play(mk_to(1), Indicate(keys[0].lab, color=HILITE), run_time=0.6)
            b.wait(b.until_word("back,"))
            b.play(mk_to(0), Indicate(keys[1].lab, color=HILITE), run_time=0.6)
            b.wait(b.until_word("run"))
            b.play(mk_to(3), Indicate(keys[2].lab, color=HILITE), run_time=0.7)
            b.play(Indicate(keys[3].lab, color=HILITE), run_time=0.4)
            b.wait_until("grid")
            b.play(FadeOut(VGroup(pills, link_ar, pause, marker, keys)), run_time=0.2)
            b.play(LaggedStart(*[FadeIn(g, scale=0.9) for g in cells_g], lag_ratio=0.04), run_time=0.4)
            self.add(*fills)
            anims = [t.animate(run_time=race_t[k], rate_func=linear).set_value(1) for k, t in enumerate(trackers)]
            lb_anims = [Succession(Wait(race_t[order[i]]), FadeIn(top3[i], shift=UP * 0.15)) for i in range(3)]
            b.play(AnimationGroup(*anims, FadeIn(lb_lab), *lb_anims), run_time=max(race_t))
            b.wait(max(0.0, b.remaining() - 0.4))
            b.play(FadeOut(*self.mobjects), run_time=0.4)

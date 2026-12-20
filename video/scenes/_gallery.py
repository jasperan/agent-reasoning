"""Static gallery of every component. Render stills (also the font smoke test):

    python -m manim -ql -s scenes/_gallery.py GalleryA GalleryB GalleryC GalleryD
    (use -qh for full-res PNGs; PNGs land in build/media/images/_gallery/)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *  # noqa


class GalleryA(Scene):
    """Typography + chips + stamp + section header."""

    def construct(self):
        hdr = SectionHeader("Part 2 of 6 · Topic", "Optional context line")
        t1 = T("Title: Computer Modern Serif", TITLE).move_to([0, 2.2, 0])
        t2 = T("Heading: one fact, stored once", HEADING, PROJ).next_to(t1, DOWN, buff=0.3)
        t3 = T("Body text in Computer Modern: ligatures fi fl, 2,700 items.", BODY).next_to(t2, DOWN, buff=0.25)
        t4 = VGroup(T("Label 26", LABEL, MUTED), T("Small 22", SMALL, MUTED), Mono("mono: SELECT id FROM t", SMALL),
                    Tx(r"C = \sum_i w_i\,c_i", size=BODY)).arrange(RIGHT, buff=0.7).next_to(t3, DOWN, buff=0.3)
        chips = VGroup(Chip("projection", PROJ), Chip("document", DOC, filled=True), Chip("cost", HOT),
                       Chip("graph", GRAPH), Chip("today", HILITE, filled=True)).arrange(RIGHT, buff=0.3)
        chips.next_to(t4, DOWN, buff=0.4)
        stamp = Stamp("COST RISES", HOT, size=30).move_to([-3.4, -2.55, 0])
        stamp2 = Stamp("ONE SOURCE OF TRUTH", PROJ, size=30).move_to([3.0, -2.55, 0])
        self.add(hdr, t1, t2, t3, t4, chips, stamp, stamp2)


class GalleryB(Scene):
    """Doc card, mini docs, row table, db cylinder, consumer icons."""

    def construct(self):
        card = DocCard([("_id", "1042"), ("name", '"Ada Lovelace"'), ("office", '"Zurich"'),
                        ("clients", "[ ... 340 ]")], title="advisor", color=DOC)
        card.move_to([-4.2, 2.05, 0])
        card2 = DocCard([("client", '"C-77"'), ("advisor", '{ "name": "Ada" }')], title="client",
                        color=DOC, width=4.6).move_to([-4.2, -0.65, 0])
        hl = SurroundingRectangle(card2.line("advisor"), color=HOT, buff=0.06)
        crowd = doc_crowd(60, 12, DOC).move_to([2.2, 2.75, 0])
        crowd2 = doc_crowd(24, 12, DOC, stripe=HOT).next_to(crowd, DOWN, buff=0.3)
        tab = RowTable(["id", "name", "office"], [["1042", "Ada Lovelace", "Zurich"], ["1043", "Bo Park", "Oslo"]],
                       header_color=ROW).move_to([3.2, -0.45, 0])
        row_hl = tab.row_rect(1)
        db = DBCylinder("advisors", ROW).move_to([-5.0, -2.75, 0]).scale(0.8)
        db2 = DBCylinder("orders", PROJ, width=1.4, height=1.2).move_to([-2.9, -2.75, 0])
        icons = VGroup(*[ConsumerIcon(n) for n in ["app", "dashboard", "api", "report", "search", "ai", "iot", "admin"]])
        icons.arrange(RIGHT, buff=0.3).scale(0.8).move_to([2.4, -2.5, 0])
        self.add(card, card2, hl, crowd, crowd2, tab, row_hl, db, db2, icons)


class GalleryC(Scene):
    """Knobs + cost chart."""

    def construct(self):
        labels = ["Diversity", "Read/write", "Locality"]
        kp = KnobPanel(labels, [(0.8, "many shapes", False), (0.9, "read-heavy", False), (0.15, "scattered", True)])
        kp.scale(0.62).move_to([-4.4, 2.3, 0])
        k2 = KnobPanel(labels, [(0.2, "one shape", False), (0.3, "balanced", False), (0.9, "local", False)])
        k2.scale(0.62).move_to([-4.4, -0.3, 0])
        ch = CostChart("copies per fact", "cost", (1, 1e6), (0, 10),
                       lambda x: 0.6 + 1.1 * np.log10(x), lambda x: 3.0 + 0.05 * np.log10(x),
                       breakeven_x=10 ** 1.4, log_x=True, x_length=5.2, y_length=3.0, legend="inside")
        ch.move_to([2.9, 0.2, 0])
        self.add(kp, k2, ch, ch.marker(1e5, "today"))


class GalleryD(Scene):
    """Code blocks + terminal + linear chart."""

    def construct(self):
        sql = CodeBlock(["select a.name,", "       json_arrayagg(c.name) clients  -- projection",
                         "  from advisors a join clients c on c.advisor_id = a.id",
                         " where a.office = 'Zurich'", " group by a.name", " fetch first 10 rows only;"], "sql")
        sql.move_to([-2.0, 2.45, 0])
        js = CodeBlock(['db.advisors.find({ office: "Zurich" },', '  { name: 1, "clients.name": 1 })'], "js")
        js.move_to([-3.4, 0.2, 0])
        js2 = CodeBlock(["{", '  "_id": 1042,', '  "name": "Ada",', '  "tags": [1, 2]', "}"], "json")
        js2.move_to([4.6, 2.3, 0])
        term = Terminal(["$ sql demo@localhost/free", "SQL> select count(*) from advisors;", "  COUNT(*)",
                         "----------", "      2700"], title="shell")
        term.move_to([-3.6, -2.0, 0])
        ch = CostChart("updates per second", "cost", (0, 10), (0, 14), lambda x: x * 0.9 + 0.3,
                       lambda x: 2.2 + 0 * x, breakeven_x=2.1, x_length=3.4, y_length=2.4, legend="inside")
        ch.move_to([4.6, -1.1, 0])
        self.add(sql, js, js2, term, ch)

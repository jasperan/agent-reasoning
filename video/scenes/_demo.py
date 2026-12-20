"""Pipeline demo: chapter card, beats, marks, at_word sync, lib Indicate and a few components.

    python tts.py --script scenes/_demo_script.py
    python build.py all --script scenes/_demo_script.py -q l
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *  # noqa: E402,F401,F403


class _Demo(NarratedScene):
    SCENE_ID = "_Demo"

    def construct(self):
        play_chapter_card(self, "Demo", "Narrated explainer", hold=0.4)
        self.add(SectionHeader("Part 1 of 1 · Demo", "smoke test"))

        with self.beat("b01") as b:
            fact = Chip("office = Zurich", ROW, filled=False, font_size=BODY).move_to([0, 0.8, 0])
            b.play(FadeIn(fact, shift=UP * 0.3), until="fact")
            b.wait(b.until_word("office"))
            self.play(Indicate(fact, color=HILITE), run_time=0.6)
            card = DocCard([("_id", "1042"), ("name", '"Ada"'), ("office", '"Zurich"')],
                           title="advisor", color=DOC).move_to([-3.2, -0.9, 0])
            b.wait_until("card")
            self.play(fact.animate.move_to([3.6, 2.4, 0]).scale(0.8), FadeIn(card), run_time=0.7)
            row = RowTable(["id", "office"], [["1042", "Zurich"]]).move_to([3.3, -1.0, 0])
            self.play(FadeIn(row), run_time=0.6)

        with self.beat("b02") as b:
            code = CodeBlock(["select office, count(*)", "  from advisors", " group by office;"],
                             "sql").move_to([0, -2.0, 0])
            b.wait_until("code")
            self.play(FadeIn(code), run_time=0.5)
            b.wait_until("end")
            self.play(FadeIn(Stamp("NO COPIES", PROJ).move_to([0, 2.2, 0]), scale=1.4), run_time=0.4)
        self.silence(0.5)

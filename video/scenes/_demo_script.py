"""Tiny demo script (same shape as script.py) used to smoke-test the pipeline."""
TITLE = "Pipeline demo"
SLUG = "demo"
VOICE = "af_heart"
SPEED = 1.1
PRONUNCIATIONS = []   # project-specific (regex, respelling) pairs; tts.py ships generic defaults
SCENES = [
    {"id": "_Demo",
     "title": "Demo",
     "design": "Exercises chapter card, beat/mark/at_word sync, lib Indicate and a few components.",
     "beats": [
         {"id": "b01",
          "text": "Here is one fact: [[fact]]the office an advisor works from. "
                  "[[card]]Store it once, and every view reads from it.",
          "visual": "Chip for the fact; DocCard and RowTable appear on the card mark."},
         {"id": "b02",
          "text": "A GROUP BY query reads it [[code]]like this, [[end]]with no copies.",
          "visual": "CodeBlock on the code mark, Stamp on the end mark."},
     ]},
]

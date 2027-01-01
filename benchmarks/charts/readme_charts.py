# /// script
# requires-python = ">=3.10"
# dependencies = ["fonttools>=4.50"]
# ///
"""Draw the README charts from the per-question results and print the numbers behind them.

    uv run benchmarks/charts/readme_charts.py

Each chart is written twice, for GitHub's light and dark themes. data/README.md describes the data.
"""

import csv
import gzip
import sys
from collections import defaultdict
from math import comb, log10, sqrt
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1] / "assets" / "brand"))

from outline import text  # noqa: E402

DATA = HERE / "data" / "qwen3.5-4b-20261227.tsv.gz"
RERUN = HERE / "data" / "qwen3.5-4b-20270101.tsv.gz"
THEMES = {
    "dark": {
        "fg": "#e9eaee",
        "quiet": "#a3a9b8",
        "amber": "#e0a253",
        "steel": "#7d94ab",
        "grid": "#2a2f38",
    },
    "light": {
        "fg": "#14171c",
        "quiet": "#59606e",
        "amber": "#a8690f",
        "steel": "#5b748d",
        "grid": "#dfe2e7",
    },
}
LABELS = {
    "standard": "Direct answer",
    "native_thinking": "Native thinking",
    "cot": "Chain of Thought",
    "consistency": "Self-Consistency",
    "mcts": "MCTS",
    "refinement": "Refinement Loop",
    "analogical": "Analogical",
    "reflection": "Self-Reflection",
    "socratic": "Socratic",
    "debate": "Debate",
    "tot": "Tree of Thoughts",
    "decomposed": "Decomposed",
    "least_to_most": "Least-to-Most",
    "auto": "+auto",
}
Z = 1.96
W = 700


def load():
    """{run: {strategy: {question id: row}}}, where a run is its question count or "rerun"."""
    runs = defaultdict(lambda: defaultdict(dict))
    for path in (DATA, RERUN):
        with gzip.open(path, "rt") as f:
            for row in csv.DictReader(f, delimiter="\t"):
                run = "rerun" if path == RERUN else int(row["questions"])
                runs[run][row["strategy"]][row["question_id"]] = row
    return runs


def accuracy(rows):
    """Percent correct with its 95% Wilson interval."""
    n = len(rows)
    p = sum(r["correct"] == "1" for r in rows.values()) / n
    mid = (p + Z * Z / (2 * n)) / (1 + Z * Z / n)
    half = Z * sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / (1 + Z * Z / n)
    return 100 * p, 100 * (mid - half), 100 * (mid + half)


def tokens(rows):
    return sum(int(r["prompt_tokens"]) + int(r["completion_tokens"]) for r in rows.values()) / len(
        rows
    )


def calls(rows):
    return sum(int(r["calls"]) for r in rows.values()) / len(rows)


def gain(rows, base):
    """Accuracy lead over ``base`` on the same questions: points, 95% interval, McNemar p."""
    n = len(rows)
    won = sum(r["correct"] > base[q]["correct"] for q, r in rows.items())
    lost = sum(r["correct"] < base[q]["correct"] for q, r in rows.items())
    diff = (won - lost) / n
    half = Z * sqrt(won + lost - (won - lost) ** 2 / n) / n
    m = won + lost
    p = min(1, 2 * sum(comb(m, i) for i in range(min(won, lost) + 1)) / 2**m) if m else 1
    return 100 * diff, 100 * (diff - half), 100 * (diff + half), p


class Canvas:
    def __init__(self, height, theme):
        self.height, self.c, self.parts = height, THEMES[theme], []

    def line(self, x1, y1, x2, y2, color, w=1, dash=None):
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        self.parts.append(
            f'<path d="M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}" stroke="{self.c[color]}" '
            f'stroke-width="{w}"{extra}/>'
        )

    def dot(self, x, y, color, r=7):
        self.parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{self.c[color]}"/>')

    def ring(self, x, y, color, r=6):
        """A hollow point: a reference, not one of the strategies."""
        self.parts.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="none" '
            f'stroke="{self.c[color]}" stroke-width="2.5"/>'
        )

    def text(self, x, y, content, size=15, color="quiet", bold=False, anchor="start"):
        font = "Geist-SemiBold" if bold else "Geist-Regular"
        self.parts.append(text(x, y, content, size, self.c[color], font, anchor))

    def write(self, name, theme, label):
        (HERE / f"{name}-{theme}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {self.height}" '
            f'role="img" aria-label="{label}">\n' + "\n".join(self.parts) + "\n</svg>\n"
        )


def scatter(name, theme, run, strategies, title, notes, ys, label, place):
    """Accuracy against tokens per question. ``place`` puts each label: (dx, dy, anchor)."""
    top, bottom, left, right = 112, 418, 52, W - 16
    lo, hi = 2, log10(30000)
    c = Canvas(480, theme)

    def px(v):
        return left + (log10(v) - lo) / (hi - lo) * (right - left)

    def py(v):
        return bottom - (v - ys[0]) / (ys[1] - ys[0]) * (bottom - top)

    c.text(0, 24, title, 22, "fg", bold=True)
    for i, note in enumerate(notes):
        c.text(0, 50 + 21 * i, note)
    for v in range(ys[0], ys[1] + 1, ys[2]):
        c.text(left - 10, py(v) + 5, f"{v}%", anchor="end")
    c.line(left, bottom, right, bottom, "grid", 1.5)
    for v in (100, 300, 1000, 3000, 10000, 30000):
        c.text(px(v), bottom + 24, f"{v:,}", anchor="end" if v == 30000 else "middle")
    c.text((left + right) / 2, bottom + 50, "Tokens per question (log scale)", anchor="middle")

    base = run["standard"]
    c.line(left, py(accuracy(base)[0]), right, py(accuracy(base)[0]), "quiet", 1.5, "3 5")
    for s in strategies:
        rows = run[s]
        acc, low, high = accuracy(rows)
        x, y = px(tokens(rows)), py(acc)
        reference = s in ("standard", "native_thinking")
        color = "quiet" if reference else "amber" if gain(rows, base)[1] > 0 else "steel"
        gap = 7 if reference else 0
        c.line(x, py(low), x, y + gap, color, 2.5)
        c.line(x, y - gap, x, py(high), color, 2.5)
        (c.ring if reference else c.dot)(x, y, color)
        dx, dy, anchor = place[s]
        c.text(x + dx, y + dy, LABELS[s], 17, "fg", True, anchor)
        c.text(
            x + dx,
            y + dy + 20,
            f"{acc:.1f}%, {tokens(rows):,.0f} tokens",
            15,
            "quiet",
            False,
            anchor,
        )
    c.write(name, theme, label)


def forest(name, theme, runs):
    """Each strategy's lead over a direct answer to the same questions, with its token bill."""
    groups = [
        (1000, "1,000 questions", ["consistency", "native_thinking", "cot", "mcts"]),
        (400, "400 questions", ["refinement", "analogical", "reflection", "socratic", "debate"]),
        # Bugs spoiled the December runs of these three, see data/README.md.
        (
            "rerun",
            "Same 400 questions, January 2027 rerun after bug fixes",
            ["decomposed", "tot", "least_to_most"],
        ),
    ]
    row, left, right = 32, 180, W - 84
    lo, hi = -12, 8
    height = 118 + sum(34 + row * len(g) for *_, g in groups) + 54
    c = Canvas(height, theme)

    def px(v):
        return left + (v - lo) / (hi - lo) * (right - left)

    c.text(0, 24, "Most strategies we measured do not beat a direct answer", 22, "fg", bold=True)
    c.text(
        0,
        50,
        "Accuracy lead over a direct answer to the same questions, in points, with 95% interval.",
    )
    c.text(
        0,
        71,
        "Qwen3.5-4B. Amber: clearly better. Hollow: no strategy. Tokens: multiple of a direct answer.",
    )
    y, bottom = 112, height - 50
    for v in range(lo, hi + 1, 4):
        c.text(px(v), bottom + 22, f"{v:+d}".replace("-", "\u2212") if v else "0", anchor="middle")
    c.text(W, 126, "Tokens", anchor="end")
    for n, title, names in groups:
        y += 14
        c.text(0, y, title)
        y += 28
        for v in range(lo, hi + 1, 4):
            ends = y - 18, y + row * (len(names) - 1) + 18
            c.line(px(v), ends[0], px(v), ends[1], "grid" if v else "quiet", 1 if v else 1.5)
        base = runs[n]["standard"]
        for s in names:
            diff, low, high, _ = gain(runs[n][s], base)
            reference = s == "native_thinking"
            color = "quiet" if reference else "amber" if low > 0 else "steel"
            gap = 7 if reference else 0
            c.line(px(low), y, px(diff) - gap, y, color, 2.5)
            c.line(px(diff) + gap, y, px(high), y, color, 2.5)
            (c.ring if reference else c.dot)(px(diff), y, color)
            c.text(0, y + 6, LABELS[s], 17, "fg")
            ratio = tokens(runs[n][s]) / tokens(base)
            c.text(
                W, y + 6, f"{ratio:.1f}x" if ratio < 10 else f"{ratio:.0f}x", 17, "fg", anchor="end"
            )
            y += row
        y -= 8
    c.write(name, theme, "Accuracy lead of twelve methods over a direct answer")


def main():
    runs = load()
    print(
        "questions  strategy                  accuracy  95% interval  calls   tokens  lead      p"
    )
    for n, run in runs.items():
        base = runs[1000]["standard"] if n == 200 else run["standard"]
        for s, rows in sorted(run.items(), key=lambda kv: -accuracy(kv[1])[0]):
            acc, low, high = accuracy(rows)
            diff, *_, p = gain(rows, base)
            if n == 400 and s in ("tot", "decomposed", "least_to_most"):
                s += " (spoiled)"
            print(
                f"{n:9}  {s:24} {acc:8.1f}%  {low:.1f}-{high:.1f}    {calls(rows):6.2f} "
                f"{tokens(rows):8,.0f} {diff:+5.1f} {p:6.4f}"
            )

    same_200 = {s: {q: rows[q] for q in runs[200]["auto"]} for s, rows in runs[1000].items()}
    same_200["auto"] = runs[200]["auto"]
    print("\nThe same 200 questions")
    for s in ("auto", "consistency", "cot", "standard"):
        acc, low, high = accuracy(same_200[s])
        print(f"{s:12} {acc:.1f}% {low:.1f}-{high:.1f} {tokens(same_200[s]):,.0f} tokens")

    for theme in THEMES:
        scatter(
            "accuracy-vs-tokens",
            theme,
            runs[1000],
            ["standard", "cot", "native_thinking", "consistency", "mcts"],
            "Native thinking and Self-Consistency lead. MCTS does not.",
            [
                "Qwen3.5-4B, 1,000 short-answer questions, 95% intervals. Dotted line: direct answer.",
                "Only those two are clearly better than a direct answer. Hollow: no strategy.",
            ],
            (78, 92, 2),
            "Accuracy against tokens per question for five ways to answer 1,000 questions",
            {
                "standard": (14, 30, "start"),
                "cot": (-14, -34, "end"),
                "native_thinking": (-14, -44, "end"),
                "consistency": (14, -24, "start"),
                "mcts": (-14, 48, "end"),
            },
        )
        scatter(
            "auto-vs-tokens",
            theme,
            same_200,
            ["standard", "cot", "auto", "consistency"],
            "+auto votes only when it has to",
            [
                "Qwen3.5-4B, the same 200 questions for all four, 95% intervals. +auto made 2.4 calls",
                "a question, Self-Consistency 5. Amber: clearly better than a direct answer.",
            ],
            (68, 96, 4),
            "Accuracy against tokens per question for +auto and three others on 200 questions",
            {
                "standard": (0, 90, "middle"),
                "cot": (14, 34, "start"),
                "auto": (-14, -30, "end"),
                "consistency": (14, -24, "start"),
            },
        )
        forest("gain-over-direct", theme, runs)


if __name__ == "__main__":
    main()

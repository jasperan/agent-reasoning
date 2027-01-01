# /// script
# requires-python = ">=3.11"
# dependencies = ["fonttools[woff]", "playwright"]
# ///
"""Build presentation.html and export every slide as slide-NN.png.

    uv run docs/slides/build.py

A copy goes to interactive/public/slides/, which the site serves as /slides/.

Numbers and model output come from interactive/data/, the font files from assets/brand/fonts/.
The PNG export drives the installed Google Chrome.
"""

import argparse
import base64
import html
import io
import json
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PUBLIC = ROOT / "interactive/public/slides/index.html"
DATA = ROOT / "interactive/data"
MARK = (
    '<path fill="#e0a253" d="M1 8V5H5V1H11V5H15V8H13V7H9V3H7V7H3V8Z"/>'
    '<path fill="#e9eaee" d="M1 8V11H5V15H11V11H15V8H13V9H9V13H7V9H3V8Z"/>'
)
NAMES = {
    "standard": "Direct, thinking off",
    "native_thinking": "Model's own thinking",
    "auto": "Auto",
    "consistency": "Self-Consistency",
    "cot": "Chain of Thought",
    "mcts": "Monte Carlo Tree Search",
    "analogical": "Analogical",
    "refinement": "Refinement Loop",
    "reflection": "Self-Reflection",
    "socratic": "Socratic",
    "debate": "Debate",
    "tot": "Tree of Thoughts",
    "decomposed": "Decomposition",
    "least_to_most": "Least-to-Most",
}


def run(name):
    return json.loads((DATA / "runs" / f"{name}.json").read_text())


def finals(events, kind, key="id"):
    return list({e["data"][key]: e["data"] for e in events if e["event_type"] == kind}.values())


def font_face(path, family, weight, text):
    font = TTFont(path)
    options = subset.Options(flavor="woff2", layout_features=["*"])
    cut = subset.Subsetter(options)
    cut.populate(text=text)
    cut.subset(font)
    font.flavor = "woff2"
    buffer = io.BytesIO()
    font.save(buffer)
    data = base64.b64encode(buffer.getvalue()).decode()
    return (
        f'@font-face{{font-family:"{family}";font-weight:{weight};font-display:block;'
        f'src:url(data:font/woff2;base64,{data}) format("woff2")}}'
    )


def name(model, suffix=""):
    return f'<span class="mono">{model}<b>{suffix}</b></span>'


def slide(body, notes, cls=""):
    return (
        f'<section class="slide {cls}" data-notes="{html.escape("|".join(notes))}">{body}</section>'
    )


def references_first(rows):
    """The model's own thinking, then the direct answer, then the strategies."""
    order = ["native_thinking", "standard"]
    return sorted(rows, key=lambda r: order.index(r["id"]) if r["id"] in order else len(order))


def by_set(rows):
    """Accuracy per question set. An arrow marks a clear difference from the direct answer."""
    base = next(r for r in rows if r["id"] == "standard")["sets"]
    heads = [
        ("mmlu", "MMLU"),
        ("arc_challenge", "ARC"),
        ("gsm8k", "GSM8K, maths"),
        ("hellaswag", "HellaSwag"),
    ]
    out = [
        '<table class="sets"><tr><th></th>',
        *(f"<th>{label}</th>" for _, label in heads),
        "</tr>",
    ]
    for r in rows:
        out.append(f"<tr><th>{NAMES[r['id']]}</th>")
        for key, _ in heads:
            score, p = r["sets"][key]["accuracy"], r["sets"][key]["p"]
            mark = (
                ""
                if r["id"] == "standard" or p >= 0.05
                else "↑"
                if score > base[key]["accuracy"]
                else "↓"
            )
            out.append(f'<td class="{"up" if mark == "↑" else ""}">{score:.1f}<i>{mark}</i></td>')
        out.append("</tr>")
    return "".join(out) + "</table>"


def examples(runs):
    """The first example: one row per name, with the run that has the middle token total."""
    what = {
        "": "Ollama as usual: the model thinks, then answers",
        "+cot": "Writes numbered steps, then the answer",
        "+auto": "Answers, checks itself once, and the two agree",
        "+consistency": "Answers five times; the most common answer wins",
    }
    out = [
        '<table class="sets examples"><tr><th>Name</th><th>What happens</th><th>Calls</th><th>Tokens</th><th>Range</th></tr>'
    ]
    for suffix, text in what.items():
        mine = sorted(
            (r for r in runs if r["model"] == "qwen3.5:4b" + suffix), key=lambda r: r["tokens"]
        )
        middle = mine[len(mine) // 2]
        out.append(
            f"<tr><th>{name('qwen3.5:4b', suffix)}</th><th>{text}</th><td>{middle['calls']}</td>"
            f"<td>{middle['tokens']:,}</td><td class='quiet'>{mine[0]['tokens']:,} to {mine[-1]['tokens']:,}</td></tr>"
        )
    return "".join(out) + "</table>"


def chart(*groups, step, low=65, high=92):
    """Accuracy with 95% intervals. Each (label, rows) group has a line at its first row."""
    left, width, head, split = 600, 720, 64, 92
    height = head + step * sum(len(rows) for _, rows in groups) + split * (len(groups) - 1)

    def x(value):
        return left + (value - low) / (high - low) * width

    out = [
        f'<svg class="chart" viewBox="0 0 1696 {height}" width="1696" role="img" '
        'aria-label="Accuracy with 95% intervals, tokens and calls">'
    ]
    out.append('<g class="head"><text x="430" y="24">Correct, with 95% interval</text>')
    out.append(
        '<text x="1500" y="24" text-anchor="end">Tokens</text><text x="1696" y="24" text-anchor="end">Calls</text></g>'
    )
    placed, top = [], head
    for label, rows in groups:
        line = x(rows[0]["accuracy"])
        out.append(
            f'<g class="head"><text x="0" y="{top - 20 if placed else 24}">{label}</text></g>'
        )
        out.append(
            f'<path d="M{line:.1f} {top - 14}V{top + step * len(rows)}" stroke="#5a6070" stroke-width="2"/>'
        )
        placed += [(r, top + step * i + step / 2) for i, r in enumerate(rows)]
        top += step * len(rows) + split
    for r, y in placed:
        color = "#7d94ab" if r["id"] in ("standard", "native_thinking") else "#e0a253"
        a, b = map(x, r["interval"])
        at = x(r["accuracy"])
        out.append(
            f'<text x="0" y="{y + 10}">{NAMES[r["id"]]}</text>'
            f'<text class="mono" x="430" y="{y + 10}">{r["accuracy"]:.1f}%</text>'
            f'<path d="M{a:.1f} {y}H{b:.1f}" stroke="{color}" stroke-opacity=".5" stroke-width="8"/>'
            f'<circle cx="{at:.1f}" cy="{y}" r="11" fill="{color}"/>'
            f'<text class="mono" x="1500" y="{y + 10}" text-anchor="end">{r["tokens"]:,}</text>'
            f'<text class="mono" x="1696" y="{y + 10}" text-anchor="end">{r["calls"]:g}</text>'
        )
    return "".join(out) + "</svg>"


def tree(recording):
    """The recorded Monte Carlo tree: mean scores, and the path that wrote the answer."""
    nodes = finals(recording["events"], "mcts_node")
    by_id = {n["id"]: n for n in nodes}
    root = nodes[0]["id"]
    kids, visits, total = {}, dict.fromkeys(by_id, 0), dict.fromkeys(by_id, 0.0)
    for n in nodes[1:]:
        kids.setdefault(n["parent_id"], []).append(n["id"])
        at = n["id"]
        while at:
            visits[at] += 1
            total[at] += n["score"]
            at = by_id[at]["parent_id"]
    mean = {i: total[i] / visits[i] for i in by_id}
    path = [root]
    while path[-1] in kids:
        path.append(max(kids[path[-1]], key=mean.get))
    spots, leaf = {}, 0

    def place(node):
        nonlocal leaf
        if node in kids:
            spots[node] = sum(place(c) for c in kids[node]) / len(kids[node])
        else:
            spots[node], leaf = leaf, leaf + 1
        return spots[node]

    place(root)
    width, gap = 1040, 124
    height = 64 + max(n["depth"] for n in nodes) * gap

    def xy(node):
        return (spots[node] + 0.5) / leaf * width, 32 + by_id[node]["depth"] * gap

    out = [
        f'<svg viewBox="0 0 {width} {height}" width="{width}" role="img" aria-label="Recorded search tree">'
    ]
    for n in nodes[1:]:
        (x1, y1), (x2, y2) = xy(n["parent_id"]), xy(n["id"])
        on = n["id"] in path
        out.append(
            f'<path d="M{x1:.0f} {y1 + 28}L{x2:.0f} {y2 - 28}" stroke="{"#e0a253" if on else "#5a6070"}" '
            f'stroke-width="{4 if on else 2}"/>'
        )
    for node in by_id:
        x, y = xy(node)
        on = node in path
        half = 82 if node == root else 44
        label = "Question" if node == root else f"{mean[node]:.2f}"
        out.append(
            f'<rect x="{x - half:.0f}" y="{y - 28}" width="{2 * half}" height="56" rx="8" fill="#0e1013" '
            f'stroke="{"#e0a253" if on else "#5a6070"}" stroke-width="2"/>'
            f'<text class="mono" x="{x:.0f}" y="{y + 10}" text-anchor="middle" fill="{"#e0a253" if on else "#a3a9b8"}">{label}</text>'
        )
    return "".join(out) + "</svg>"


def slides():
    results = json.loads((DATA / "results.json").read_text())
    search = run("mcts--game24")
    hero = json.loads((DATA / "hero.json").read_text())
    strategies = json.loads((DATA / "strategies.json").read_text())
    count = len(strategies) - 1
    main_rows = references_first(results["1000"])
    others = references_first(r for r in results["400"] if r["id"] not in ("mcts", "cot"))

    yield slide(
        f'<div class="brand"><svg viewBox="0 0 16 16" width="80" height="80">{MARK}</svg><span>agent-reasoning</span></div>'
        f'<h1 class="name">{name("qwen3.5:4b", "+auto")}</h1>'
        "<p class='lead'>Add a reasoning strategy to any Ollama model by changing its name.</p>",
        [
            "The whole idea is in the model name: everything after the plus is new.",
            "It runs on your machine, in front of Ollama.",
        ],
        "cover",
    )
    yield slide(
        "<h2>One question, four model names</h2>"
        f'<p class="question">{hero["request"]["prompt"]}</p>'
        + examples(hero["runs"])
        + '<p class="source">Five runs per name through the gateway; all 20 answers were 36. Tokens are prompt plus reply: the middle run, and the range.</p>',
        [
            "The plain name is Ollama as usual: this model thinks by default.",
            "An easy question on purpose. It shows what each name does and costs, not which is right more often.",
            "Auto was not cheaper in every single run: the cheapest plain run used 481 tokens, the dearest Auto run 487.",
        ],
    )
    yield slide(
        "<h2>The gateway reads the name and does the rest</h2>"
        '<div class="flow"><div><h3>Your app</h3><p>Sends its usual Ollama or OpenAI request to port 8080</p></div>'
        '<div class="on"><h3>Gateway</h3><p>Splits the name at the plus and picks the strategy</p></div>'
        "<div><h3>Strategy</h3><p>Makes one or many plain calls and reads each reply</p></div>"
        "<div><h3>Ollama</h3><p>Runs the same model as before</p></div></div>"
        '<ul class="facts"><li>A name without a plus is forwarded unchanged.</li><li>The answer comes back as usual, with the steps beside it in <span class="mono">thinking</span>.</li>'
        "<li>An unknown strategy is refused with a 400 and the list of valid names.</li></ul>",
        [
            "Nothing is fine-tuned and no weights change.",
            "The gateway has no login and listens on localhost by default.",
        ],
    )
    yield slide(
        "<h2>Install, start, ask</h2>"
        "<pre>ollama pull qwen3.5:4b\n"
        'pip install "agent-reasoning[server]"\n'
        "agent-reasoning-server --port 8080</pre>"
        "<pre>curl http://localhost:8080/api/generate -d '{\n"
        '  "model": "qwen3.5:4b<b>+auto</b>",\n'
        '  "prompt": "What is 15% of 240?",\n'
        '  "stream": false\n'
        "}'</pre>",
        ["Ollama has to be running.", "The model is a 3.3 GB download."],
    )
    yield slide(
        "<h2>You can read how the answer was reached</h2>"
        f'<div class="split"><div>{tree(search)}</div><div><h3>Monte Carlo Tree Search, recorded</h3>'
        f'<p class="quiet">{html.escape(search["question"])}</p>'
        f"<p>{search['calls']} calls. Each number is the mean of the model's own scores from that step down. Amber has the best mean at every level and wrote the answer:</p>"
        '<p class="mono">(7 - 8 ÷ 8) × 4 = 24</p>'
        "<p>The explorer has a recording like this for every strategy.</p></div></div>"
        '<p class="source">jasperan.github.io/agent-reasoning</p>',
        [
            "The scores are the model's opinion of its own steps.",
            "The terminal app draws the same kind of tree live.",
        ],
    )
    yield slide(
        f"<h2>{count} strategies, from one call to 41</h2>"
        '<div class="groups">'
        "<div><h3>Ask again and compare</h3><p>Auto</p><p>Self-Consistency</p></div>"
        "<div><h3>Show the working</h3><p>Chain of Thought</p><p>Least-to-Most</p><p>Decomposition</p></div>"
        "<div><h3>Search</h3><p>Tree of Thoughts</p><p>Monte Carlo Tree Search</p></div>"
        "<div><h3>Use tools</h3><p>ReAct</p><p>Recursive</p></div>"
        "<div><h3>Draft and revise</h3><p>Self-Reflection</p><p>Refinement Loop</p><p>Refinement Pipeline</p></div>"
        "<div><h3>Change the angle</h3><p>Debate</p><p>Socratic</p><p>Analogical</p></div>"
        "<div><h3>Choose for me</h3><p>Meta-Reasoning</p></div></div>",
        [
            "Most implement or adapt a published method. Each page of the explorer links its paper.",
            "Auto usually makes two calls; tree search makes 41.",
        ],
    )
    yield slide(
        "<h2>Auto is as accurate as the model's own thinking,<br>with 47% fewer tokens</h2>"
        + chart(("Method", main_rows), step=88)
        + '<p class="source">Qwen3.5-4B, 1,000 short questions, December 2026 and January 2027, served by vLLM, not Ollama. Line: the model\'s own thinking. '
        "23 of its replies hit 15,900 tokens and count as wrong; on the other 977, Auto is about a point behind, within noise, with 41% fewer tokens (1,207, not 2,031).</p>",
        [
            "Thinking is what the plain model name does by default in Ollama, so it is the fair rival.",
            "Auto: 88.0% at 1,239 tokens. Own thinking: 87.2% at 2,353. The difference in accuracy is noise, p = 0.41, so say as accurate, not better.",
            "No strategy clearly beats the model's own thinking. Self-Consistency is level with it too, for more tokens.",
            "MCTS is clearly behind it. Chain of Thought is too close to call, against it and against a direct answer.",
        ],
    )
    yield slide(
        "<h2>Where a strategy helps depends on the question</h2>"
        + by_set(main_rows)
        + "<div class=\"asked\"><p><b>Maths prompt:</b> Solve the following math problem step by step. At the end, state the final numerical answer after '####'.</p>"
        "<p><b>The other three:</b> Answer the following question by selecting the correct option (A, B, C, or D). State your answer as a single letter.</p></div>"
        '<p class="source">Percent correct, 250 questions per set. ↑ clearly ahead of the direct answer on that set, p below 0.05.</p>',
        [
            "On multiple choice the direct answer is nearly always one bare letter, so there is room to gain.",
            "On maths the prompt already asks for steps, so even the direct answer works step by step.",
            "On HellaSwag nothing helps.",
        ],
        "dense",
    )
    yield slide(
        "<h2>Most strategies we measured<br>do not beat a direct answer</h2>"
        + chart(("December 2026", others), ("January 2027, bugs fixed", results["rerun"]), step=51)
        + '<p class="source">Qwen3.5-4B, 400 short questions, served by vLLM, not Ollama. Line: first row of each group. Release 1.2.0 lacks the January fixes.</p>',
        [
            "Our test covers 12 of the 16 strategies. Two clearly beat a direct answer: Self-Consistency and Auto.",
            "None of the strategies here is clearly different from a direct answer. Socratic and Debate are clearly behind the model's own thinking.",
            "Bugs spoiled the December runs of Tree of Thoughts, Decomposition and Least-to-Most, so they ran again in January on the same 400 questions. Compare them with the January direct answer only.",
            "The January scores need a version newer than 1.2.0.",
            "Chain of Thought and MCTS are two slides back, with more questions.",
            "These methods target writing, planning and open questions, which this does not measure.",
        ],
        "dense",
    )
    yield slide(
        "<h2>Which one to use</h2>"
        '<dl class="pick">'
        f"<dt>{name('qwen3.5:4b')}</dt><dd>What you have today. It thinks first, and no strategy clearly beats it.</dd>"
        f"<dt>{name('', '+standard')}</dt><dd>The cheapest reply. Thinking is off.</dd>"
        f"<dt>{name('', '+auto')}</dt><dd>Short answers: as accurate as thinking, 47% fewer tokens.</dd>"
        f"<dt>{name('', '+react')}</dt><dd>Questions that need a lookup; it can also use a calculator.</dd>"
        f"<dt>{name('', '+cot')}</dt><dd>Writing, or when you want to read the working.</dd>"
        f"<dt>{name('', '+refinement')}</dt><dd>A text that needs more than one draft.</dd></dl>"
        '<p class="source">github.com/jasperan/agent-reasoning</p>',
        [
            "The Auto figure is from 1,000 short questions. It checks itself once and votes only on a disagreement.",
            "Try the bare model first and compare.",
        ],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fonts", type=Path, default=ROOT / "assets/brand/fonts")
    args = parser.parse_args()
    body = "\n".join(slides())
    icon = base64.b64encode((ROOT / "assets/brand/favicon.svg").read_bytes()).decode()
    page = (HERE / "template.html").read_text().replace("ICON_DATA", icon)
    text = "".join(map(chr, range(32, 127))) + "".join(set(body)) + "‹›"
    faces = "\n".join(
        font_face(args.fonts / file, family, weight, text)
        for file, family, weight in [
            ("Geist-Regular.ttf", "Deck Geist", 400),
            ("Geist-Medium.ttf", "Deck Geist", 500),
            ("GeistMono-Medium.ttf", "Deck Geist Mono", 400),
        ]
    )
    target = HERE / "presentation.html"
    deck = page.replace("/* FONTS */", faces).replace("<!-- SLIDES -->", body)
    target.write_text(deck)
    PUBLIC.parent.mkdir(exist_ok=True)
    PUBLIC.write_text(deck)

    from playwright.sync_api import sync_playwright

    for old in HERE.glob("slide-*.png"):
        old.unlink()
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        tab = browser.new_page(viewport={"width": 1280, "height": 720})
        tab.goto(target.as_uri())
        tab.evaluate("document.fonts.ready")
        tab.add_style_tag(content=".controls { display: none !important }")
        total = tab.locator(".slide").count()
        for i in range(1, total + 1):
            tab.evaluate("n => { location.hash = n }", str(i))
            tab.wait_for_timeout(120)
            tab.screenshot(path=HERE / f"slide-{i:02}.png")
        browser.close()
    print(f"{target.name}: {total} slides, {target.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()

# /// script
# requires-python = ">=3.11"
# dependencies = ["fonttools[woff]", "playwright"]
# ///
"""Build presentation.html and export every slide as slide-NN.png.

    uv run docs/slides/build.py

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
DATA = ROOT / "interactive/data"
MARK = (
    '<path fill="#e0a253" d="M1 8V5H5V1H11V5H15V8H13V7H9V3H7V7H3V8Z"/>'
    '<path fill="#e9eaee" d="M1 8V11H5V15H11V11H15V8H13V9H9V13H7V9H3V8Z"/>'
)
NAMES = {
    "standard": "Direct answer",
    "native_thinking": "Model's own thinking",
    "consistency": "Self-Consistency",
    "cot": "Chain of Thought",
    "mcts": "Monte Carlo Tree Search",
    "tot": "Tree of Thoughts",
    "analogical": "Analogical",
    "refinement": "Refinement Loop",
    "reflection": "Self-Reflection",
    "socratic": "Socratic",
    "debate": "Debate",
    "decomposed": "Decomposition",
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
    return f'<section class="slide {cls}" data-notes="{html.escape("|".join(notes))}">{body}</section>'


def chart(rows, step=84, low=65, high=92):
    """Accuracy with 95% intervals, one row per strategy, a line at the direct answer."""
    base = next(r for r in rows if r["id"] == "standard")
    top, left, width = 64, 600, 720

    def x(value):
        return left + (value - low) / (high - low) * width

    out = [
        f'<svg class="chart" viewBox="0 0 1696 {top + step * len(rows)}" width="1696" role="img" '
        'aria-label="Accuracy with 95% intervals, tokens and calls">'
    ]
    out.append('<g class="head"><text x="0" y="24">Strategy</text>')
    out.append('<text x="430" y="24">Correct, with 95% interval</text>')
    out.append('<text x="1500" y="24" text-anchor="end">Tokens</text><text x="1696" y="24" text-anchor="end">Calls</text></g>')
    line = x(base["accuracy"])
    out.append(f'<path d="M{line:.1f} {top - 14}V{top + step * len(rows)}" stroke="#5a6070" stroke-width="2"/>')
    for i, r in enumerate(rows):
        y = top + step * i + step / 2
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
    """The recorded Tree of Thoughts search with the model's own scores."""
    nodes = finals(recording["events"], "node")
    kids = {}
    for n in nodes:
        kids.setdefault(n["parent_id"] or "root", []).append(n["id"])
    by_id = {n["id"]: n for n in nodes}
    spots, leaf = {}, 0

    def place(node):
        nonlocal leaf
        children = kids.get(node, [])
        if children:
            at = sum(place(c) for c in children) / len(children)
        else:
            at, leaf = leaf, leaf + 1
        spots[node] = at
        return at

    place("root")
    deepest = max(n["depth"] for n in nodes)
    best = max((n for n in nodes if n["depth"] == deepest), key=lambda n: n["score"])
    path = {"root"}
    while best:
        path.add(best["id"])
        best = by_id.get(best["parent_id"])
    width, gap = 1040, 168

    def xy(node):
        depth = 0 if node == "root" else by_id[node]["depth"]
        return (spots[node] + 0.5) / leaf * width, 40 + depth * gap

    out = [f'<svg viewBox="0 0 {width} {80 + deepest * gap}" width="{width}" role="img" aria-label="Recorded search tree">']
    for n in nodes:
        (x1, y1), (x2, y2) = xy(n["parent_id"] or "root"), xy(n["id"])
        on = n["id"] in path
        dash = ' stroke-dasharray="6 8"' if n["is_pruned"] else ""
        out.append(
            f'<path d="M{x1:.0f} {y1 + 30}L{x2:.0f} {y2 - 30}" stroke="{"#e0a253" if on else "#5a6070"}" '
            f'stroke-width="{4 if on else 2}"{dash}/>'
        )
    for node in ["root", *by_id]:
        x, y = xy(node)
        on = node in path
        label = "Question" if node == "root" else f'{by_id[node]["score"]:.2f}'
        half = 82 if node == "root" else 48
        dash = ' stroke-dasharray="6 6"' if node != "root" and by_id[node]["is_pruned"] else ""
        out.append(
            f'<rect x="{x - half:.0f}" y="{y - 28}" width="{2 * half}" height="56" rx="8" fill="#0e1013" '
            f'stroke="{"#e0a253" if on else "#5a6070"}" stroke-width="2"{dash}/>'
            f'<text class="mono" x="{x:.0f}" y="{y + 10}" text-anchor="middle" fill="{"#e0a253" if on else "#a3a9b8"}">{label}</text>'
        )
    return "".join(out) + "</svg>"


def slides():
    results = json.loads((DATA / "results.json").read_text())
    direct, voted, jugs = run("standard--mul-hard"), run("consistency--hero"), run("tot--jugs")
    attempts = finals(voted["events"], "sample")
    votes = sum(a["key"] == voted["answer"] for a in attempts)
    strategies = json.loads((DATA / "strategies.json").read_text())
    count = len(strategies) - 1
    others = [r for r in results["400"] if r["id"] not in ("mcts", "cot", "native_thinking")]
    dropped = sum(n["is_pruned"] for n in finals(jugs["events"], "node"))

    yield slide(
        f'<div class="brand"><svg viewBox="0 0 16 16" width="80" height="80">{MARK}</svg><span>agent-reasoning</span></div>'
        f'<h1 class="name">{name("qwen3.5:4b", "+cot")}</h1>'
        "<p class='lead'>Add a reasoning strategy to any Ollama model by changing its name.</p>",
        ["The whole idea is in the model name: everything after the plus is new.", "It runs on your machine, in front of Ollama."],
        "cover",
    )
    yield slide(
        "<h2>One question, two model names</h2>"
        f'<p class="question">{direct["question"]}</p>'
        '<div class="two"><div class="box">'
        f'<p>{name("qwen3.5:4b")}</p><p class="answer">{direct["answer"]}</p>'
        f'<p class="quiet">Wrong. 1 call, {direct["completion_tokens"]} tokens.</p></div><div class="box">'
        f'<p>{name("qwen3.5:4b", "+consistency")}</p><p class="answer on">{voted["answer"]}</p>'
        f'<p class="quiet">Right. {voted["calls"]} calls, {votes} votes of {len(attempts)}, {voted["completion_tokens"]:,} tokens.</p></div></div>'
        '<p class="source">Two recorded runs of version 1.2.0. Question picked because the direct answer misses it.</p>',
        ["Self-Consistency asks five times and takes the most common answer.", "We chose this question. The scores over 1,000 questions come later."],
    )
    yield slide(
        "<h2>The gateway reads the name and does the rest</h2>"
        '<div class="flow"><div><h3>Your app</h3><p>Sends its usual Ollama or OpenAI request to port 8080</p></div>'
        '<div class="on"><h3>Gateway</h3><p>Splits the name at the plus and picks the strategy</p></div>'
        "<div><h3>Strategy</h3><p>Makes one or many plain calls and reads each reply</p></div>"
        "<div><h3>Ollama</h3><p>Runs the same model as before</p></div></div>"
        f'<ul class="facts"><li>A name without a plus is forwarded unchanged.</li><li>The answer comes back as usual, with the trace beside it in <span class="mono">thinking</span>.</li>'
        "<li>An unknown strategy is refused with a 400 and the list of valid names.</li></ul>",
        ["Nothing is fine-tuned and no weights change.", "The gateway has no login and listens on localhost by default."],
    )
    yield slide(
        "<h2>Install, start, ask</h2>"
        "<pre>ollama pull qwen3.5:4b\n"
        'pip install "agent-reasoning[server]"\n'
        "agent-reasoning-server --port 8080</pre>"
        "<pre>curl http://localhost:8080/api/generate -d '{\n"
        '  "model": "qwen3.5:4b<b>+consistency</b>",\n'
        '  "prompt": "What is 4,817 * 36? Reply with the number only.",\n'
        '  "stream": false\n'
        "}'</pre>",
        ["Ollama has to be running.", "The model is a 3.3 GB download."],
    )
    yield slide(
        "<h2>You can read how the answer was reached</h2>"
        f'<div class="split"><div>{tree(jugs)}</div><div><h3>Tree of Thoughts, recorded</h3>'
        f'<p class="quiet">{html.escape(jugs["question"])}</p>'
        f'<p>{jugs["calls"]} calls. Each number is the model\'s own score for a path. Dashed branches were dropped, {dropped} in all. Amber wrote the answer.</p>'
        "<p>The explorer has a recording like this for every strategy.</p></div></div>"
        '<p class="source">jasperan.github.io/agent-reasoning</p>',
        ["The scores are the model's opinion of its own steps.", "Five of these ten branches are only the model's introduction: version 1.2.0 counts it as an option.", "The terminal app draws the same tree live."],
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
        ["Most implement or adapt a published method. Each page of the explorer links its paper.", "Auto usually makes two calls; tree search makes 41."],
    )
    yield slide(
        "<h2>Voting and native thinking lead, at a price</h2>" + chart(results["1000"], step=112) +
        '<p class="source">Qwen3.5-4B, 1,000 short questions, December 2026, served by vLLM. Scale 65% to 92%.</p>',
        ["Self-Consistency leads a direct answer by 4.5 points, p = 0.0001.", "Chain of Thought and MCTS are too close to call.", "Native thinking needs no strategy and is level with voting."],
    )
    yield slide(
        "<h2>Most strategies do not beat a direct answer</h2>" + chart(others) +
        '<p class="source">Qwen3.5-4B, 400 short questions, December 2026, served by vLLM. Scale 65% to 92%.</p>',
        ["Only Decomposition is clearly different, and it is worse.", "Chain of Thought and MCTS are on the slide before, with more questions.", "These methods target writing, planning and open questions, which this does not measure."],
        "dense",
    )
    yield slide(
        "<h2>Which one to use</h2>"
        '<dl class="pick">'
        f'<dt>{name("qwen3.5:4b")}</dt><dd>First. It is the cheapest by far and often enough.</dd>'
        f'<dt>{name("", "+auto")}</dt><dd>Short, definite answers. Checks itself once and votes only on a disagreement.</dd>'
        f'<dt>{name("", "+react")}</dt><dd>Facts from outside the model, or exact arithmetic.</dd>'
        f'<dt>{name("", "+cot")}</dt><dd>You want to read the working.</dd>'
        f'<dt>{name("", "+refinement")}</dt><dd>A text that needs more than one draft.</dd></dl>'
        '<p class="source">github.com/jasperan/agent-reasoning</p>',
        ["On 200 questions, Auto was level with Self-Consistency at less than half the tokens.", "Try the bare model first and compare."],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fonts", type=Path, default=ROOT / "assets/brand/fonts")
    args = parser.parse_args()
    body = "\n".join(slides())
    page = (HERE / "template.html").read_text()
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
    target.write_text(page.replace("/* FONTS */", faces).replace("<!-- SLIDES -->", body))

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

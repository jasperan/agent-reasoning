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
    out.append(
        '<text x="1500" y="24" text-anchor="end">Tokens</text><text x="1696" y="24" text-anchor="end">Calls</text></g>'
    )
    line = x(base["accuracy"])
    out.append(
        f'<path d="M{line:.1f} {top - 14}V{top + step * len(rows)}" stroke="#5a6070" stroke-width="2"/>'
    )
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
    direct, voted, search = run("standard--mul-hard"), run("consistency--hero"), run("mcts--game24")
    attempts = finals(voted["events"], "sample")
    votes = sum(a["key"] == voted["answer"] for a in attempts)
    strategies = json.loads((DATA / "strategies.json").read_text())
    count = len(strategies) - 1
    others = [r for r in results["400"] if r["id"] not in ("mcts", "cot", "native_thinking")]

    yield slide(
        f'<div class="brand"><svg viewBox="0 0 16 16" width="80" height="80">{MARK}</svg><span>agent-reasoning</span></div>'
        f'<h1 class="name">{name("qwen3.5:4b", "+cot")}</h1>'
        "<p class='lead'>Add a reasoning strategy to any Ollama model by changing its name.</p>",
        [
            "The whole idea is in the model name: everything after the plus is new.",
            "It runs on your machine, in front of Ollama.",
        ],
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
        [
            "Self-Consistency asks five times and takes the most common answer.",
            "We chose this question. The scores over 1,000 questions come later.",
        ],
    )
    yield slide(
        "<h2>The gateway reads the name and does the rest</h2>"
        '<div class="flow"><div><h3>Your app</h3><p>Sends its usual Ollama or OpenAI request to port 8080</p></div>'
        '<div class="on"><h3>Gateway</h3><p>Splits the name at the plus and picks the strategy</p></div>'
        "<div><h3>Strategy</h3><p>Makes one or many plain calls and reads each reply</p></div>"
        "<div><h3>Ollama</h3><p>Runs the same model as before</p></div></div>"
        '<ul class="facts"><li>A name without a plus is forwarded unchanged.</li><li>The answer comes back as usual, with the trace beside it in <span class="mono">thinking</span>.</li>'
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
        '  "model": "qwen3.5:4b<b>+consistency</b>",\n'
        '  "prompt": "What is 4,817 * 36? Reply with the number only.",\n'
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
        "<h2>Voting and native thinking lead, at a price</h2>"
        + chart(results["1000"], step=112)
        + '<p class="source">Qwen3.5-4B, 1,000 short questions, December 2026, served by vLLM. Scale 65% to 92%.</p>',
        [
            "Self-Consistency leads a direct answer by 4.5 points, p = 0.0001.",
            "Chain of Thought and MCTS are too close to call.",
            "Native thinking needs no strategy and is level with voting.",
        ],
    )
    yield slide(
        "<h2>Most strategies we measured<br>do not beat a direct answer</h2>"
        + chart(others, step=102)
        + '<p class="source">Qwen3.5-4B, 400 short questions, December 2026, served by vLLM. Scale 65% to 92%.</p>',
        [
            "Our test covers 12 of the 16 strategies. Two clearly beat a direct answer, Self-Consistency and Auto; ten do not.",
            "None of these is clearly different from a direct answer. Debate comes closest to clearly worse, p = 0.05.",
            "Tree of Thoughts, Decomposition and Least-to-Most are on the next slide, because bugs spoiled this run of them.",
            "Chain of Thought and MCTS are on the slide before, with more questions.",
            "These methods target writing, planning and open questions, which this does not measure.",
        ],
        "dense",
    )
    yield slide(
        "<h2>Three strategies, measured again<br>after bug fixes: no clear gain</h2>"
        + chart(results["rerun"], step=112)
        + '<p class="source">Qwen3.5-4B, the same 400 questions, January 2027, served by vLLM. Scale 65% to 92%. Needs a version after 1.2.0.</p>',
        [
            "None of the three clearly beats a direct answer. Least-to-Most is 3.2 points behind, p = 0.09.",
            "The direct answer was run again on the same day, so compare with this one and not the slide before.",
            "The fix took Decomposition from 71.2% to 81.5%.",
        ],
    )
    yield slide(
        "<h2>Which one to use</h2>"
        '<dl class="pick">'
        f"<dt>{name('qwen3.5:4b')}</dt><dd>First. It is the cheapest by far and often enough.</dd>"
        f"<dt>{name('', '+auto')}</dt><dd>Short, definite answers. Checks itself once and votes only on a disagreement.</dd>"
        f"<dt>{name('', '+react')}</dt><dd>Facts from outside the model, or exact arithmetic.</dd>"
        f"<dt>{name('', '+cot')}</dt><dd>You want to read the working.</dd>"
        f"<dt>{name('', '+refinement')}</dt><dd>A text that needs more than one draft.</dd></dl>"
        '<p class="source">github.com/jasperan/agent-reasoning</p>',
        [
            "On 200 questions, Auto was level with Self-Consistency at less than half the tokens.",
            "Try the bare model first and compare.",
        ],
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

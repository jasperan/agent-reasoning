"""Build data/results.json for the results chart from the graded benchmark answers.

    python interactive/scripts/build_results.py [folder]

Input, from benchmarks/charts/data/ unless another folder is given, one row per question and strategy:
qwen3.5-4b-20261227.tsv.gz, and the rerun of three repaired strategies, qwen3.5-4b-20270101.tsv.gz.
The rerun has its own direct answer and is never mixed with the first run.
"""

import csv
import gzip
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "benchmarks/charts/data"
OUT = ROOT / "interactive/data/results.json"

# Prototypes and superseded variants are not what the package runs today. Bugs spoiled the first runs
# of Tree of Thoughts, Decomposition and Least-to-Most; the rerun replaces them.
SKIP = {
    "tot",
    "decomposed",
    "auto_prototype",
    "least_to_most",
    "least_to_most_prototype",
    "consistency_k20",
}


def wilson(correct, n, z=1.96):
    p, z2 = correct / n, z * z
    middle = (p + z2 / (2 * n)) / (1 + z2 / n)
    half = z / (1 + z2 / n) * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n))
    return [round(100 * (middle - half), 1), round(100 * (middle + half), 1)]


def mcnemar(only_a, only_b):
    """Two-sided exact p for paired right/wrong answers."""
    n, k = only_a + only_b, min(only_a, only_b)
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2**n)


def load(path, skip=()):
    runs = defaultdict(lambda: defaultdict(dict))
    with gzip.open(path, "rt") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            if row["strategy"] not in skip:
                runs[int(row["questions"])][row["strategy"]][row["question_id"]] = row
    return runs


def main():
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else SOURCE
    runs = load(source / "qwen3.5-4b-20261227.tsv.gz", SKIP)

    # +auto ran on 200 of the 1,000 questions; compare it on exactly those.
    subset = runs[200]["auto"]
    for strategy in ("standard", "cot", "consistency"):
        runs[200][strategy] = {q: runs[1000][strategy][q] for q in subset}

    groups = [(str(size), strategies) for size, strategies in sorted(runs.items(), reverse=True)]
    groups.append(("rerun", load(source / "qwen3.5-4b-20270101.tsv.gz")[400]))

    results = {}
    for group, strategies in groups:
        base = strategies["standard"]
        rows = []
        for strategy, answers in strategies.items():
            n = len(answers)
            right = {q for q, r in answers.items() if r["correct"] == "1"}
            base_right = {q for q, r in base.items() if r["correct"] == "1"}
            tokens = sum(
                int(r["prompt_tokens"]) + int(r["completion_tokens"]) for r in answers.values()
            )
            rows.append(
                {
                    "id": strategy,
                    "accuracy": round(100 * len(right) / n, 1),
                    "interval": wilson(len(right), n),
                    "calls": round(sum(int(r["calls"]) for r in answers.values()) / n, 1),
                    "tokens": round(tokens / n),
                    "p": round(mcnemar(len(right - base_right), len(base_right - right)), 4),
                }
            )
        rows.sort(key=lambda r: -r["accuracy"])
        results[group] = rows
    OUT.write_text(json.dumps(results, indent=1) + "\n")
    for group, rows in results.items():
        for r in rows:
            print(group, r["id"], r["accuracy"], r["interval"], r["calls"], r["tokens"], r["p"])


if __name__ == "__main__":
    main()

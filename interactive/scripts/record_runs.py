"""Record real strategy runs for the explorer.

The explorer shows no scripted model output: every reply, score, vote and tool result on
the page comes from a run saved by this script in ``data/runs/``.

    # from the repository root, with Ollama running and qwen3.5:4b pulled
    uv run python interactive/scripts/record_runs.py            # everything
    uv run python interactive/scripts/record_runs.py cot tot    # some strategies

Model output is sampled, so a new recording gives different text and scores.
"""

import argparse
import json
import subprocess
import threading
from importlib.metadata import version
from pathlib import Path

import agent_reasoning
from agent_reasoning.agent_metadata import AGENT_METADATA
from agent_reasoning.agents import AGENT_MAP
from agent_reasoning.agents.meta import MetaReasoningAgent
from agent_reasoning.agents.parsing import answer_key
from agent_reasoning.client import OllamaClient
from agent_reasoning.config import DEFAULT_MODEL, get_ollama_host

DATA = Path(__file__).resolve().parents[1] / "data"
OUT = DATA / "runs"
PROMPT_LIMIT = 1500

MUL_HARD = "What is 4,817 * 36? Reply with the number only."
MUL_EASY = "What is 347 * 86? Reply with the number only."
GATEWAY = "Write the word 'gateway' backwards."
CLOCK = "What is the angle between the hour and minute hands of a clock at 3:15?"
JUGS = "I have a 3-gallon and a 5-gallon jug. How do I measure exactly 4 gallons?"
GAME24 = "Use the numbers 4, 7, 8 and 8 exactly once each, with + - * / and brackets, to make 24."
DEPLOY = (
    "A deploy starts at 22:50 and has 7 stages of 14 minutes with a 3 minute pause between "
    "stages. At what time does it finish?"
)

# strategy -> [(slug, question, constructor arguments)]
RUNS = {
    "standard": [("mul-hard", MUL_HARD, {}), ("mul-easy", MUL_EASY, {}), ("deploy", DEPLOY, {})],
    "cot": [("mul-easy", MUL_EASY, {}), ("deploy", DEPLOY, {})],
    "auto": [
        ("mul-easy", MUL_EASY, {}),
        ("gateway", GATEWAY, {}),
        ("open", "Explain in three short paragraphs why log files fill up disks.", {}),
    ],
    # "hero" is the run at the top of the page. The others take ten samples, the most the
    # agent's own tuner offers, so that the page can recount any smaller number.
    "consistency": [
        ("hero", MUL_HARD, {}),
        ("gateway", GATEWAY, {"samples": 10}),
        ("clock", CLOCK, {"samples": 10}),
    ],
    "tot": [("jugs", JUGS, {}), ("game24", GAME24, {})],
    "mcts": [("game24", GAME24, {}), ("jugs", JUGS, {})],
    "react": [
        (
            "fuji",
            "How tall is Mount Fuji in feet? Look up the height in metres, then convert it.",
            {},
        ),
        ("mul-hard", MUL_HARD, {}),
    ],
    "recursive": [
        ("digits", "How many whole numbers from 1 to 1000 contain the digit 7?", {}),
        ("gateway", GATEWAY, {}),
    ],
    "reflection": [
        ("recursion", "Explain recursion in one sentence.", {}),
        ("mul-hard", MUL_HARD, {}),
    ],
    "refinement": [
        ("dns", "In under 120 words, explain DNS caching to a new developer.", {}),
        (
            "commit",
            "Write a commit message for a change that retries failed uploads three times.",
            {},
        ),
    ],
    "complex_refinement": [("btree", "In under 200 words, explain what a B-tree index is.", {})],
    "decomposed": [
        ("blog", "Plan the move of a personal blog from WordPress to a static site.", {}),
        ("deploy", DEPLOY, {}),
    ],
    "least_to_most": [("deploy", DEPLOY, {})],
    "debate": [("monorepo", "Should a team of five keep all its services in one repository?", {})],
    "analogical": [
        (
            "retries",
            "How can a service stop client retries from keeping it down after an outage?",
            {},
        )
    ],
    "socratic": [("tests", "When is it reasonable to ship code without tests?", {})],
    "meta": [],  # saved as one file of classifications, see classify()
}

# One query per routing category, in the order of MetaReasoningAgent.ROUTING_TABLE.
ROUTED_QUERIES = [
    "What is 15% of 340?",
    "If all bloops are razzies and some razzies are lazzies, are some bloops lazzies?",
    "Write a short poem about rain on a tin roof.",
    "Who wrote the first version of SQLite?",
    "Compare three laptops under 1,000 euros, pick one, then list the accessories I need.",
    "Write a Python function that merges two sorted lists.",
    "Is nuclear energy safe?",
    "How is a software cache like a desk drawer?",
    "Do we have free will?",
    "Plan a week of training for a first 10 km run.",
    "Tell me about Lisbon.",
]


class RecordingClient(OllamaClient):
    """OllamaClient that keeps every prompt and reply."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.log = []
        self._log_lock = threading.Lock()

    def generate(self, prompt, **kwargs):
        with self._log_lock:
            entry = {"prompt": prompt[:PROMPT_LIMIT], "reply": ""}
            if len(prompt) > PROMPT_LIMIT:
                entry["prompt_cut"] = len(prompt) - PROMPT_LIMIT
            self.log.append(entry)
        for chunk in super().generate(prompt, **kwargs):
            entry["reply"] += chunk
            yield chunk


def coalesce(events):
    """Drop text chunks and keep only the last of consecutive updates of one object."""
    kept = []
    for event in events:
        if event["event_type"] in ("text", "chunk", "query", "final", "chain_step"):
            continue
        if (
            event["is_update"]
            and kept
            and kept[-1]["event_type"] == event["event_type"]
            and _identity(kept[-1]["data"]) == _identity(event["data"])
        ):
            event["is_update"] = kept[-1]["is_update"]
            kept[-1] = event
        else:
            kept.append(event)
    return kept


def _identity(data):
    if not isinstance(data, dict):
        return None
    keys = ("id", "step", "iteration", "round_num", "question_num", "stage_index")
    return tuple(data.get(k) for k in (*keys, "iteration_in_stage", "phase"))


def source_commit():
    """Last commit that changed the package."""
    package = Path(agent_reasoning.__file__).parent
    git = ["git", "-C", str(package), "log", "-1", "--format=%h", "--", "."]
    return subprocess.run(git, capture_output=True, text=True, check=True).stdout.strip()


def record(strategy, question, params, model, host, commit):
    agent = AGENT_MAP[strategy](model=model, base_url=host, **params)
    agent.client = RecordingClient(model=model, base_url=host)
    events, text = [], []
    for event in agent.stream_structured(question):
        item = json.loads(json.dumps(event.to_dict()))
        if item["event_type"] == "text":
            text.append(item["data"])
        if item["event_type"] == "sample":
            # The form in which the strategy compares answers when it counts votes.
            item["data"]["key"] = answer_key(item["data"]["answer"]) or item["data"]["answer"]
        events.append(item)
    return {
        "strategy": strategy,
        "question": question,
        "params": params,
        "model": model,
        "version": version("agent-reasoning"),
        "commit": commit,
        "calls": agent.client.calls,
        "prompt_tokens": agent.client.prompt_tokens,
        "completion_tokens": agent.client.completion_tokens,
        "answer": agent.last_answer,
        "log": agent.client.log,
        "events": coalesce(events),
        "trace": "".join(text),
    }


def classify(model, host, commit):
    agent = MetaReasoningAgent(model=model, base_url=host)
    rows = []
    for query in ROUTED_QUERIES:
        result = agent._classify_query(query)
        rows.append(
            {"query": query, **result, "strategy": agent.ROUTING_TABLE[result["query_type"]]}
        )
    return {
        "model": model,
        "version": version("agent-reasoning"),
        "commit": commit,
        "table": agent.ROUTING_TABLE,
        "queries": rows,
    }


def registry():
    """Every strategy the gateway accepts, with its aliases, read from the code."""
    return [
        {
            "id": agent_id,
            "aliases": [
                alias
                for alias, cls in AGENT_MAP.items()
                if cls is AGENT_MAP[agent_id] and alias != agent_id
            ],
            "parameters": {k: v["default"] for k, v in meta["parameters"].items()},
        }
        for agent_id, meta in AGENT_METADATA.items()
    ]


def save(name, data):
    (OUT / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("strategies", nargs="*", help="strategies to record (default: all)")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--ollama-host", default=None)
    parser.add_argument("--registry", action="store_true", help="only refresh data/strategies.json")
    parser.add_argument(
        "--unreleased",
        action="store_true",
        help="the package has changes made after its version number: save the commit as well",
    )
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    (DATA / "strategies.json").write_text(json.dumps(registry(), indent=1) + "\n")
    if args.registry:
        return
    host = args.ollama_host or get_ollama_host()
    unknown = set(args.strategies) - set(RUNS)
    if unknown:
        parser.error(f"unknown strategies: {', '.join(sorted(unknown))}")

    commit = source_commit() if args.unreleased else None
    for strategy in args.strategies or RUNS:
        for slug, question, params in RUNS[strategy]:
            run = record(strategy, question, params, args.model, host, commit)
            save(f"{strategy}--{slug}", run)
            print(
                f"{strategy}--{slug}: {run['calls']} calls, {run['completion_tokens']} tokens",
                flush=True,
            )
        if strategy == "meta":
            save("meta--routing", classify(args.model, host, commit))
            print("meta--routing: saved", flush=True)


if __name__ == "__main__":
    main()

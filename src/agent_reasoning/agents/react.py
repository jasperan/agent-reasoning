import ast
import html
import re

from termcolor import colored

from agent_reasoning.agents.base import BaseAgent
from agent_reasoning.agents.parsing import leaves_out_text
from agent_reasoning.config import DEFAULT_MODEL
from agent_reasoning.visualization.models import ReActStep, StreamEvent, TaskStatus

_MAX_EXPRESSION_LENGTH = 500
_MAX_POW_RESULT_BITS = 100_000


def _bounded_pow(base, exponent):
    """``base ** exponent`` refusing results large enough to stall the process."""
    if isinstance(base, int) and isinstance(exponent, int) and exponent > 0:
        if base.bit_length() * exponent > _MAX_POW_RESULT_BITS:
            raise ValueError("exponent too large")
    return base**exponent


def _eval_math_node(node: ast.AST, names: dict):
    """Recursively evaluate one arithmetic AST node."""
    if isinstance(node, ast.Constant):
        # bool is a subclass of int; excluding it keeps the tool numeric.
        if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return node.value
        raise ValueError("only numeric literals are allowed")

    if isinstance(node, ast.Name):
        if node.id in names:
            return names[node.id]
        raise ValueError(f"unknown name: {node.id}")

    if isinstance(node, ast.UnaryOp):
        operand = _eval_math_node(node.operand, names)
        if isinstance(node.op, ast.USub):
            return -operand
        if isinstance(node.op, ast.UAdd):
            return +operand
        raise ValueError("unsupported unary operator")

    if isinstance(node, ast.BinOp):
        left = _eval_math_node(node.left, names)
        right = _eval_math_node(node.right, names)
        operations = {
            ast.Add: lambda a, b: a + b,
            ast.Sub: lambda a, b: a - b,
            ast.Mult: lambda a, b: a * b,
            ast.Div: lambda a, b: a / b,
            ast.FloorDiv: lambda a, b: a // b,
            ast.Mod: lambda a, b: a % b,
            ast.Pow: _bounded_pow,
        }
        for op_type, operation in operations.items():
            if isinstance(node.op, op_type):
                return operation(left, right)
        raise ValueError("unsupported binary operator")

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in names:
            raise ValueError("only whitelisted functions may be called")
        if node.keywords:
            raise ValueError("keyword arguments are not supported")
        return names[node.func.id](*[_eval_math_node(arg, names) for arg in node.args])

    raise ValueError(f"unsupported expression element: {type(node).__name__}")


def _safe_math_eval(expression: str, allowed_names: dict):
    """Evaluate a pure arithmetic expression without ``eval``.

    ``eval(expr, {"__builtins__": {}}, allowed)`` is not a sandbox: removing
    builtin *names* does not remove attribute *traversal*, so
    ``().__class__.__base__.__subclasses__()`` still reaches every loaded
    class and from there ``__globals__``/``__builtins__`` and arbitrary
    imports. This walks a restricted AST instead, so attribute access and
    subscripting are unrepresentable and there is nothing to traverse.
    """
    if not isinstance(expression, str):
        raise ValueError("expression must be a string")
    if len(expression) > _MAX_EXPRESSION_LENGTH:
        raise ValueError("expression too long")

    tree = ast.parse(expression.strip(), mode="eval")
    return _eval_math_node(tree.body, allowed_names)


class SearchError(Exception):
    """A search that did not run, which is not the same as one that found nothing."""


def _fetch(site, method, url, **kwargs):
    import requests

    from agent_reasoning import __version__

    # Wikipedia refuses programs that do not say who they are.
    agent = f"agent-reasoning/{__version__} (https://github.com/jasperan/agent-reasoning)"
    try:
        response = requests.request(
            method, url, headers={"User-Agent": agent}, timeout=10, **kwargs
        )
    except requests.Timeout:
        raise SearchError(f"{site} did not answer in time.") from None
    except requests.RequestException:
        raise SearchError(f"could not connect to {site}.") from None
    if not response.ok:
        raise SearchError(f"{site} answered with HTTP error {response.status_code}.")
    return response


def _plain(markup):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", markup)).split())


def _numbered(results):
    return "\n".join(f"[{i}] {title}: {text}" for i, (title, text) in enumerate(results, 1))


def _search_duckduckgo(query):
    """Results as text, or "" when there are none. After many searches it asks for a puzzle."""
    page = _fetch("DuckDuckGo", "POST", "https://html.duckduckgo.com/html/", data={"q": query}).text
    if "anomaly-modal" in page or "challenge-form" in page:
        raise SearchError("DuckDuckGo asked for proof that a person is searching.")
    results = []
    for block in page.split('class="result__a"')[1:]:
        link, _, rest = block.partition("</a>")
        snippet = re.search(r'class="result__snippet"[^>]*>(.*?)</a>', rest, re.DOTALL)
        if "duckduckgo.com/y.js" not in link:  # an advertisement
            results.append((_plain("<a" + link), _plain(snippet[1]) if snippet else ""))
    if not results and not re.search(r"no[- ]results", page, re.IGNORECASE):
        raise SearchError("DuckDuckGo sent a page this program cannot read.")
    return _numbered(results[:3])


def _search_wikipedia(query):
    """The start of each article found and the passage that matched, or "" when there are none."""
    params = {
        "action": "query",
        "format": "json",
        "formatversion": 2,
        "list": "search",
        "srsearch": query,
        "srprop": "snippet",
        "srlimit": 3,
        "generator": "search",
        "gsrsearch": query,
        "gsrlimit": 3,
        "prop": "extracts",
        "exintro": 1,
        "explaintext": 1,
        "exsentences": 2,
        "exlimit": "max",
    }
    response = _fetch("Wikipedia", "GET", "https://en.wikipedia.org/w/api.php", params=params)
    try:
        body = response.json()
    except ValueError:
        raise SearchError("Wikipedia sent a reply this program cannot read.") from None
    if "error" in body:
        raise SearchError(f"Wikipedia refused it: {body['error'].get('info', 'no reason given')}")
    found = body.get("query", {})
    intros = {page["pageid"]: page.get("extract", "") for page in found.get("pages", [])}
    return _numbered(
        (hit["title"], f"{_plain(intros.get(hit['pageid'], ''))} [...] {_plain(hit['snippet'])}")
        for hit in found.get("search", [])
    )


def _written(replies):
    """Everything the model wrote for the user, once, without its notes and "Action: none"."""
    texts = {}
    for reply in replies:
        text = re.sub(r"^[ \t*]*(?:Thought|Action):.*$", "", reply, flags=re.M).strip()
        texts.setdefault(" ".join(text.split()), text)
    return "\n\n".join(filter(None, texts.values()))


class ReActAgent(BaseAgent):
    def __init__(self, model=DEFAULT_MODEL, max_steps=5, **kwargs):
        super().__init__(model, **kwargs)
        self.name = "ReActAgent"
        self.color = "magenta"
        self.max_steps = max_steps

    def perform_tool_call(self, tool_name, tool_input):
        if tool_name == "calculate":
            try:
                allowed_names = {"abs": abs, "round": round, "min": min, "max": max}
                return str(_safe_math_eval(tool_input, allowed_names))
            except Exception as e:
                return f"Error calculating: {e}"

        elif tool_name == "web_search":
            try:
                return _search_duckduckgo(tool_input) or "No results found."
            except SearchError as e:
                failure = f"The web search failed: {e}"
            try:
                found = _search_wikipedia(tool_input) or "No results found."
            except SearchError as e:
                return f"{failure}\nWikipedia failed too: {e}"
            return f"{failure}\nWikipedia was searched instead:\n{found}"

        elif tool_name == "search":
            try:
                return _search_wikipedia(tool_input) or "No results found."
            except SearchError as e:
                return f"The Wikipedia search failed: {e}"

        else:
            return "Unknown tool"

    run_label = "Processing query with ReAct: {query}"

    def stream(self, query):
        """Yield text chunks for terminal streaming."""
        for event in self.stream_structured(query):
            if event.event_type == "text":
                yield event.data
            elif event.event_type == "react_step":
                step = event.data
                if step.status == TaskStatus.RUNNING and not event.is_update:
                    yield f"\n--- Step {step.step} ---\nAgent: "
                elif step.observation and event.is_update:
                    yield colored(f"\nObservation: {step.observation}\n", "blue")

    def _reason(self, query):
        """Structured event streaming for visualization."""
        system_prompt = """You are a Reasoning and Acting agent.
Tools:
- web_search[query]: SEARCH THE WEB. Use for ANY question about
  current events, people, companies, or news. (e.g. web_search[CEO of Google])
- calculate[expression]: Use for math. (e.g. calculate[3+3])
- search[query]: Searches Wikipedia. Use for definitions and background.

Example:
Question: Who is the CEO of Google?
Thought: I need to check current information.
Action: web_search[current CEO of Google]
Observation: Sundar Pichai is the CEO...
Final Answer: Sundar Pichai

Instructions:
1. Answer the Question.
2. triggers a tool using 'Action: tool[input]'.
3. Wait for 'Observation:' (do not generate it).
4. If a search failed or found nothing useful, say so in the Final Answer. Do not invent a result.
"""
        yield StreamEvent(event_type="query", data=query)
        messages = f"{system_prompt}\nQuestion: {query}\n"
        response_chunk = ""
        replies = []  # what the model wrote, without tool calls and their results

        for i in range(self.max_steps):
            if not self._check_budget():
                yield StreamEvent(event_type="text", data=f"\n{self._budget_exceeded_msg}\n")
                break

            step = ReActStep(step=i + 1, status=TaskStatus.RUNNING)
            yield StreamEvent(event_type="react_step", data=step)
            yield StreamEvent(event_type="text", data=f"\n--- Step {i + 1} ---\nAgent: ")

            # Stop generation at Observation: to prevent hallucinating tools output
            response_chunk = ""
            for chunk in self.client.generate(messages, stream=True, stop=["Observation:"]):
                response_chunk += chunk
                step.thought = response_chunk
                yield StreamEvent(event_type="react_step", data=step, is_update=True)
                yield StreamEvent(event_type="text", data=chunk)

            # 1. Check for Action first (prioritize tool use over hallucinated final answer)
            # Allow optional space between name and bracket like search [query]
            match = re.search(r"Action:\s*(\w+)\s*\[(.*?)\]", response_chunk, re.IGNORECASE)

            if match:
                # We found an action!
                tool_name = match.group(1).lower()
                tool_input = match.group(2)

                step.action = tool_name
                step.action_input = tool_input
                yield StreamEvent(event_type="react_step", data=step, is_update=True)

                # Update messages only up to the action
                action_full_str = match.group(0)
                idx = response_chunk.find(action_full_str)
                valid_part = response_chunk[: idx + len(action_full_str)]
                messages += valid_part

                yield StreamEvent(event_type="text", data=f"\nRunning {tool_name}...")
                observation = self.perform_tool_call(tool_name, tool_input)

                step.observation = observation
                step.status = TaskStatus.COMPLETED
                yield StreamEvent(event_type="react_step", data=step, is_update=True)

                obs_str = f"\nObservation: {observation}\n"
                yield StreamEvent(event_type="text", data=obs_str)
                messages += obs_str
                replies.append(response_chunk[:idx])
                continue

            # 2. If no action, check for final answer
            if "Final Answer:" in response_chunk:
                step.status = TaskStatus.COMPLETED
                yield StreamEvent(event_type="react_step", data=step, is_update=True)

                # Extract final answer
                final_match = re.search(
                    r"Final Answer:\**\s*(.*)", response_chunk, re.IGNORECASE | re.DOTALL
                )
                final_answer = final_match.group(1).strip() if final_match else response_chunk
                if final_match:
                    replies.append(response_chunk[: final_match.start()])
                written = _written(replies)
                if leaves_out_text(final_answer, written, query):
                    final_answer = f"{written}\n\n{final_answer}"
                yield StreamEvent(event_type="final", data=final_answer)
                return

            # 3. Neither: keep the model's own thought in the transcript so the next
            # step continues from it instead of repeating an identical prompt.
            messages += response_chunk + "\n"
            replies.append(response_chunk)

        # No final answer: any of the replies may hold it, and the last is often only small talk.
        yield StreamEvent(event_type="final", data=_written(replies) or response_chunk)

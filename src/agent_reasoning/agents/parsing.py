"""Shared parsers for extracting structured signals from free-text critiques."""

import re

# Token caps for prompts whose consumer parses a short structured reply
# (a score, a category, a one-line critique). Without them these calls inherit
# the client default of 2048 tokens and a rambling model can spend the whole
# budget on a "0.8" answer. Free-form answer generation is left uncapped.
SCORE_MAX_TOKENS = 8
BRIEF_REPLY_MAX_TOKENS = 64
JUDGE_MAX_TOKENS = 128
CRITIQUE_MAX_TOKENS = 256


# Longer "answers" are prose: two of them never match, so they cannot be voted on.
_MAX_VOTABLE_LENGTH = 80


_LIST_ITEM = re.compile(r"^(\s*)(?:[*_]{0,2}\d+[.)]|[-*•](?=\s))\s*\S")


# A label opens a line, and something sets its number apart: "### **Option 1:", "Option 1.".
# "Analyze Option D", "Unlike Option 1, ..." and "Option 1 is faster" are prose.
_OPTION_LABEL = re.compile(
    r"^[ \t>#*_-]*(?:\d+[.):][ \t]*)?[*_]*"
    r"Option[ \t]+(\d+)(?=[ \t]*(?:[*_:.)(–—-]|$))[*_ \t]*[:.)–—-]*[ \t]*",
    re.IGNORECASE | re.MULTILINE,
)


def list_items(reply: str) -> list[str]:
    """The items of a numbered or bulleted list, with their markers.

    An item keeps its wrapped lines and nested points. Prose around the list ("Here are
    the steps:", "#### 42") is dropped. A reply without a list is returned line by line.
    """
    items: list[str] = []
    outer = 0  # the indent of the list's own markers
    wrapped = False  # an item's text may go on in this line
    for line in reply.expandtabs(4).split("\n"):
        text = line.strip()
        indent = len(line) - len(line.lstrip())
        marker = _LIST_ITEM.match(line)
        if marker and (not items or indent <= outer + 1):
            outer = indent if not items else min(outer, indent)
            items.append(text)
            wrapped = True
        elif items and text and (wrapped or indent > outer + 1) and text[0] not in "#<":
            items[-1] += "\n" + text
        else:
            wrapped = False
    return items or [line.strip() for line in reply.split("\n") if line.strip()]


def labelled_options(reply: str) -> list[str]:
    """The texts that follow "Option 1", "Option 2", ..., without labels or introduction."""
    labels = []
    for match in _OPTION_LABEL.finditer(reply):
        # An option may refer back to an earlier one, so only the next number is a label.
        if not labels or int(match.group(1)) == int(labels[-1].group(1)) + 1:
            labels.append(match)
    options = []
    for label, following in zip(labels, [*labels[1:], None]):
        text = reply[label.end() : following.start() if following else None]
        title, newline, body = text.strip().partition("\n")
        # The label took the opening half of "**Option 1: Title**" with it.
        if title.count("**") % 2:
            title = title.replace("**", "", 1)
        # A rule or the markup of the next heading can be left at the end.
        if option := re.sub(r"\n[\s#*_-]*\Z", "", title.strip() + newline + body).strip():
            options.append(option)
    return options or [reply.strip()]


def find_final_answer(reply: str) -> str:
    """The text after the last "Final Answer:", else a reply that is itself one short line."""
    matches = re.findall(r"Final Answer[*_\s]*:[*_\s]*(.+)", reply, re.IGNORECASE)
    if matches:
        return matches[-1].strip()
    reply = reply.strip()
    return reply if "\n" not in reply and len(reply) <= _MAX_VOTABLE_LENGTH else ""


def answer_key(answer: str) -> str:
    """Formatting-insensitive form of a short answer, or "" if it is empty or prose.

    "42", "**42.**" and "$42.00" share a key, as do "B" and "(B) mitosis". Units are kept:
    "10 am" and "10 pm" are different answers.
    """
    key = re.sub(r"\\(?:boxed|text|mathbf|textbf|mathrm)\{([^{}]*)\}", r"\1", answer)
    key = re.sub(r"[*_`$]", "", key)
    key = " ".join(key.split()).strip(" .:;,").casefold()
    option = re.fullmatch(r"(?:option )?(?:\(([a-h])\)|([a-h])[):]?)(?:(?<=[):]) .*)?", key)
    if option:
        return option.group(1) or option.group(2)
    if re.fullmatch(r"[-+]?\d[\d,]*(?:\.\d+)?", key):
        whole, _, fraction = key.replace(",", "").partition(".")
        fraction = fraction.rstrip("0")
        return whole.lstrip("+") + (f".{fraction}" if fraction else "")
    return key if len(key) <= _MAX_VOTABLE_LENGTH else ""


def parse_score(critique: str, default: float = 0.5) -> float:
    """Extract a numeric 0-1 score from a critique response.

    Looks first for an explicit ``SCORE: X.X`` marker, then falls back to any
    bare decimal in the text, and finally returns ``default`` if nothing parses.
    """
    match = re.search(r"SCORE:\s*(0?\.\d+|1\.0|1|0)", critique, re.IGNORECASE)
    if match:
        try:
            return float(match.group(1))
        except ValueError:
            pass

    match = re.search(r"\b(0\.\d+|1\.0)\b", critique)
    if match:
        try:
            return float(match.group(1))
        except ValueError:
            pass

    return default


def parse_feedback(critique: str) -> str:
    """Extract feedback text from a critique response.

    Returns the text following a ``FEEDBACK:`` marker if present, otherwise the
    entire critique unchanged.
    """
    match = re.search(r"FEEDBACK:\s*(.+)", critique, re.IGNORECASE | re.DOTALL)
    if match:
        return match.group(1).strip()
    return critique

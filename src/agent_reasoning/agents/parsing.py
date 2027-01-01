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
        answer = matches[-1].strip()
        return "" if answer.startswith("```") else answer  # a program, not its first line
    reply = reply.strip()
    return reply if "\n" not in reply and len(reply) <= _MAX_VOTABLE_LENGTH else ""


# A heading or label that opens the conclusion: "**Final Answer:** 42", "### Final Answer".
_CONCLUSION = re.compile(
    r"[ \t>#*_-]*(?:Step[ \t]*\d+[*_ \t:.)-]*)?Final Answer(?: is)?[*_ \t]*(?::|\n)", re.IGNORECASE
)
# A last line that is nothing but the answer: "#### 42", "Answer: B", "B", "29,842".
_CLOSING_LINE = re.compile(
    r"[ \t>*_]*(?:#{4}[ \t]*[^\s#]|Answer[*_ \t]*:|(?:\(?[A-H]\)?|[-+$]{0,2}\d[\d,]*(?:\.\d+)?)[ \t.*_]*$)",
    re.IGNORECASE,
)
_ANSWER_LABEL = re.compile(
    r"[\s>#*_-]*(?:Step[ \t]*\d+[*_ \t:.)-]*)?(?:Final )?Answer(?: is)?[*_ \t]*(?::|\n)[*_\s]*",
    re.IGNORECASE,
)
# Some replies state the result under "**Conclusion:**" instead. Conclusions also sum up texts, so
# one counts only for a question about an amount, and only if a single line with a number ends it.
_CONCLUDING_HEADING = re.compile(
    r"[ \t>#*_-]*(?:Step[ \t]*\d+[*_ \t:.)-]*)?(?:Final )?Conclusion[*_ \t]*(?::|\n)", re.IGNORECASE
)
_AMOUNT_QUESTION = re.compile(
    r"\bhow (?:many|much|long|old|far|fast|tall|big|high|deep|heavy|often)\b"
    r"|\bwhat(?:'s| is) [-+$]?\d",
    re.IGNORECASE,
)
# Enough of a line to tell whether it opens an answer.
_TELLING_LENGTH = 48


def _program_length(text):
    return max(map(len, re.findall(r"```.*?(?:```|\Z)", text, re.DOTALL)), default=0)


# A request opens with what to do: "Please list ...", "Could you write ... email". Verbs such as
# "write" and "give" also open questions ("Write 3/4 as a decimal"), so they need a kind of text.
_TEXT_REQUEST = re.compile(
    r"(?:^|[.!?:\n][ \t]*)(?:(?:please|now|then|hi|hello|hey)[, ]+|(?:can|could|would|will) you +"
    r"|i (?:need|want|would like) you to +|help me +)*"
    r"(?:(?:list|draft|compose|explain|describe|summari[sz]e|outline|translate|rewrite|rephrase"
    r"|paraphrase|brainstorm|proofread)\b"
    r"|(?:write|create|make|give|generate|prepare|produce|provide|suggest|show|tell|code|implement"
    r"|build|design|plan|propose|add)\b[^.!?\n]{0,60}?\b(?:e-?mails?|letters?|messages?|notes?|posts?"
    r"|tweets?|articles?|essays?|stor(?:y|ies)|poems?|haikus?|limericks?|songs?|lyrics|jokes?"
    r"|speech(?:es)?|toasts?|slogans?|taglines?|summar(?:y|ies)|descriptions?|explanations?"
    r"|paragraphs?|sentences?|lists?|checklists?|plans?|outlines?|agendas?|steps|ideas|names|tips"
    r"|examples|reasons|ways|things|questions|code|functions?|scripts?|programs?|class(?:es)?"
    r"|quer(?:y|ies)|regex(?:es)?|tests|reviews?|reports?|recipes?|itinerar(?:y|ies)|tables?"
    r"|bios?|announcements?|invitations?|documentation|readme|replies|reply|responses?)\b)",
    re.IGNORECASE,
)


def asks_for_text(request: str) -> bool:
    """Whether a request is for a piece of writing, such as a list, an email or code."""
    return bool(_TEXT_REQUEST.search(request.strip()))


def leaves_out_text(answer: str, steps: str, request: str, ended: bool = True) -> bool:
    """Whether a closing answer may only sum up or point at the text the steps hold.

    True if it lacks the program that the steps wrote, or only shows how to call it. Unless the
    request is a question, true as well for up to three lines after longer steps: "The email is
    ready." can close an email. With ``ended`` false, more may still follow.
    """
    body = _ANSWER_LABEL.sub("", answer, count=1).strip()
    is_text = asks_for_text(request)
    if ended and not is_text and is_value(body.lstrip("# ")):
        return False
    if program := _program_length(steps):
        return 2 * _program_length(body) < program
    if re.search("[?？]", request) and not is_text:
        return False
    lines = [line for line in body.split("\n") if line.strip()]
    return len(lines) <= 3 and "\n" in steps.strip() and len(body) < len(steps)


class AnswerSplitter:
    """Tell the steps of a reply from its final answer while the reply is still arriving.

    ``feed`` and ``close`` return ``(text, is_answer)`` pairs. A line is held back until it is
    clear which of the two it is, and then released in the chunks it came in, because callers
    count them as tokens. ``answer`` is "" for a reply that never states one.

    Given the ``request``, an answer that may only sum up the steps is held back to its end, and
    does not count as one if it leaves out the text that was asked for.
    """

    def __init__(self, request="?"):
        self.answer = ""
        self._request = request
        self._asks_for_amount = bool(_AMOUNT_QUESTION.search(request))
        self._steps = ""
        self._doubtful = False  # ``answer`` may still turn out to leave something out
        self._held = ""  # starts at a line that is not decided yet
        self._chunks = []  # what ``_held`` arrived as
        self._in_step_line = False  # the rest of the current line is a step

    def feed(self, chunk):
        return self._split(chunk, ended=False)

    def close(self):
        return self._split("", ended=True)

    def _release(self, size, is_answer):
        pieces = []
        while size:
            piece, rest = self._chunks[0][:size], self._chunks[0][size:]
            self._chunks[:1] = [rest] if rest else []
            pieces.append((piece, is_answer))
            size -= len(piece)
            if not is_answer:
                self._steps += piece
        return pieces

    def _judge(self, ended):
        if leaves_out_text(self.answer, self._steps, self._request, ended):
            if not ended:
                return []
            held, self.answer = self.answer, ""
            return self._release(len(held), False)
        self._doubtful = False
        return self._release(len(self.answer), True)

    def _split(self, chunk, ended):
        if self.answer:
            self.answer += chunk
            if not self._doubtful:
                return [(chunk, True)] if chunk else []
            if chunk:
                self._chunks.append(chunk)
            return self._judge(ended)
        self._held += chunk
        if chunk:
            self._chunks.append(chunk)
        steps = 0
        while self._held:
            line, newline, rest = self._held.partition("\n")
            if self._in_step_line:
                steps += len(line + newline)
                self._held = rest
                self._in_step_line = not newline
                continue
            if not (newline or ended or len(line) >= _TELLING_LENGTH):
                break
            conclusion = _CONCLUSION.match(self._held if newline or not ended else line + "\n")
            closing = _CLOSING_LINE.match(line)
            text_follows = rest.strip(" \t\n*_#")
            states_it = line.strip(" \t*_#:").lower().removesuffix(" is")[-6:] != "answer"
            if conclusion and (states_it or text_follows) or closing and ended and not text_follows:
                self.answer, self._held = self._held, ""
                parts = self._release(steps, False)
                self._doubtful = True
                return parts + self._judge(ended)
            if (conclusion or closing) and not text_follows and not ended:
                break
            heading = self._asks_for_amount and _CONCLUDING_HEADING.match(self._held)
            if heading:
                body = [
                    part
                    for part in self._held[heading.end() :].split("\n")
                    if part.strip(" \t*_#-")
                ]
                if len(body) < 2 and not ended:
                    break
                if len(body) == 1 and re.search(r"\d", body[0]):
                    self.answer, self._held = self._held, ""
                    return self._release(steps, False) + self._judge(ended)
            steps += len(line + newline)
            self._held = rest
            self._in_step_line = not newline
        return self._release(steps, False)


def stated_answer(reply: str) -> str:
    """The closing part of a step-by-step reply that states its answer, else the whole reply."""
    splitter = AnswerSplitter()
    splitter.feed(reply)
    splitter.close()
    return splitter.answer.strip() or reply


_DURATION = re.compile(
    r"\d+ (?:days? and \d+ hours?|hours? and \d+ minutes?|minutes? and \d+ seconds?)"
)


def answer_key(answer: str) -> str:
    """Formatting-insensitive form of a short answer, or "" if it is empty or prose.

    "42", "**42.**" and "$42.00" share a key, as do "B" and "(B) mitosis", or "2 hours 5 minutes"
    with and without "and". Units are kept: "10 am" and "10 pm" are different answers.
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
    if _DURATION.fullmatch(key):
        key = key.replace(" and ", " ")
    return key if len(key) <= _MAX_VOTABLE_LENGTH else ""


def is_value(answer: str) -> bool:
    """Whether a stated answer is a number or an option, and so says everything by itself.

    Other answers may only sum up or point at the text that was asked for: "Moved to Monday",
    "See the email draft above."
    """
    key = re.sub(r"^(?:the )?(?:(?:final )?answer|it|[a-z]) (?:is|=) ", "", answer_key(answer))
    return bool(re.fullmatch(r"[a-h]|[-+~≈]?\d\S*(?: \S+){0,4}", key))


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

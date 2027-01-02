<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/brand/wordmark-dark.svg">
  <img src="assets/brand/wordmark-light.svg" alt="agent-reasoning" height="52">
</picture>
</p>

**Add a reasoning strategy to any [Ollama](https://ollama.com/) model by changing its name.**

For developers who already run local models. agent-reasoning is a small gateway that speaks Ollama's API. Ask
`qwen3.5:4b` and the model answers as usual. Ask `qwen3.5:4b+consistency` and it answers five times, and the most common
answer wins. There are 16 strategies, and each one returns its steps along with the answer.

<img src="assets/agent-reasoning-loop.gif" width="838" alt="One question, one model, and a name that changes. qwen3.5:4b uses its own thinking, +cot goes in steps, +consistency takes five paths and votes, +tot searches a tree with scored branches. Each route ends at 11.">

<sub>Drawn from recorded runs. Every route shown finds the right answer; what changes is how, and what it costs. The plain run is the middle one of ten by tokens; one of the ten ran out of room and gave no answer. The others are one run each.</sub>

| Name | Calls | Tokens | Our five runs | What happens |
|---|--:|--:|--:|---|
| `qwen3.5:4b` | 1 | 953 | 481-1,030 | Ollama as usual: the model thinks, then answers |
| `+cot` | 1 | 604 | 443-666 | It writes numbered steps, then the answer |
| `+auto` | 2 | 457 | 417-487 | It answers, checks itself once, and the two agree |
| `+consistency` | 5 | 1,815 | 1,718-1,969 | It answers five times, and the most common answer wins |

We asked "What is 15% of 240?" five times under each name, and all 20 answers were 36. `+cot` stands for the full name
`qwen3.5:4b+cot`, and so on. Tokens are prompt plus reply, for the middle run of the five. The next column is what we saw in
those five runs, not a limit: later runs went up to 807 with `+auto` and 2,415 with `+consistency`. The question is easy on
purpose: this shows what each name does and costs, not which one is right more often.

**On 1,000 short questions, `+auto` was as accurate as the model's own thinking, with 47% fewer tokens:** 88.0% at 1,239 tokens
a question, against 87.2% at 2,353. No strategy clearly beat its thinking. This is one model, Qwen3.5-4B, served by vLLM, and we
compared tokens, not time. An earlier run that limited the thinking to 8,192 tokens got 87.3% at 2,113.
[All scores, and a caveat](#does-it-help).

[Watch recorded runs](https://jasperan.github.io/agent-reasoning/) ·
[Pick a strategy](#which-strategy-when) ·
[Results](#does-it-help) ·
[Terminal UI](#terminal-ui) ·
[Python](#python)

## Install and ask

You need Python 3.10 or newer and a running [Ollama](https://ollama.com/download).

```bash
ollama pull qwen3.5:4b                   # 3.3 GB, or use a model you already have
pip install "agent-reasoning[server]"    # in a virtual environment
agent-reasoning-server                   # http://localhost:8080
```

In a second terminal:

```bash
curl -s localhost:8080/api/generate -d '{
  "model": "qwen3.5:4b+auto",
  "prompt": "A train leaves at 14:45 and arrives at 17:20. How long is the trip?",
  "stream": false
}'
```

`+auto` answers, then checks itself. `response` holds the answer, such as `Final Answer: 2 hours and 35 minutes`. `thinking`
holds the attempts and says whether they agree. Ollama uses the same two fields for thinking models.

The `ollama` command works too, and prints the steps before the answer:

```bash
OLLAMA_HOST=localhost:8080 ollama run qwen3.5:4b+auto "What is 15% of 240?"
```

**Use 1.3.0 or newer.** In 1.2.0 the `ollama` command does not work, `+cot` repeats its steps in the answer, and `+tot`,
`+decomposed` and `+least_to_most` have bugs.

The package contains the gateway and the Python API. The [terminal UI](#terminal-ui), the command line menu, the notebooks
and the benchmarks are in the repository, which needs [uv](https://docs.astral.sh/uv/):

```bash
git clone https://github.com/jasperan/agent-reasoning.git
cd agent-reasoning
uv sync --extra server
uv run python agent_cli.py
```

## Use it from the apps you have

Change the address from port 11434 to 8080, and add a strategy to the model name. For an app that sends text and reads text,
that is all.

```python
from ollama import Client

client = Client(host="http://localhost:8080")
reply = client.chat(
    model="qwen3.5:4b+auto",
    messages=[{"role": "user", "content": "Is 1,001 a prime number?"}],
)
print(reply.message.content)
```

Clients of the OpenAI API work too:

```python
from openai import OpenAI

client = OpenAI(base_url="http://localhost:8080/v1", api_key="unused")
reply = client.chat.completions.create(
    model="qwen3.5:4b+cot",
    messages=[{"role": "user", "content": "Is 1,001 a prime number?"}],
)
print(reply.choices[0].message.content)
```

- The gateway lists every installed model with every strategy, so apps with a model menu show them by name.
- A name without a `+` goes to Ollama unchanged, so chat, tools, images, output formats and embeddings keep working.
- A strategy takes text and returns text. With your own tools, an image or an output format, or on the embeddings route, it
  answers with a 400 that says so.
- Requests that manage models, such as create, copy and delete, are not forwarded. Send those to Ollama on port 11434.
- The gateway has no login and listens on your own machine only. Keep it that way: `+recursive` runs Python written by the
  model.

Endpoints, streaming, strategy settings and a remote Ollama are in [docs/gateway.md](docs/gateway.md).

## Which strategy, when

Start with `+auto` for questions that have an answer, which is what we measured. It answers directly, checks itself with one
step-by-step attempt, and votes only when the two disagree.

`+react` is for questions that need a lookup; it can also use a calculator. Check its steps: it can add facts that its search did
not return.

For an email, an article or other writing, use `+cot`. `+auto` compares answers, and two texts rarely match, so it can take up
to 11 calls. A strategy can also return only a closing line now and then. The full text is then in the steps. The other way round,
a whole reply can include the reasoning or a leftover "Final Answer" line. `+react` is wordy and can return more than one version.

| You want | Try | Model calls |
|---|---|---|
| A short, definite answer | `+auto` | usually 2, at most 11 |
| The same, and cost matters less | `+consistency` | 5 |
| A piece of writing, or to see how the model got there | `+cot` | 1 |
| A fact to look up in Wikipedia | `+react` | up to 5 |
| Counting or parsing that code does better | `+recursive` | 1 to 8, plus calls made by its code |
| A short text that gets rewritten until a critic is satisfied | `+reflection`, `+refinement` | 2 to 21 |
| A long article, checked in five stages | `+complex_refinement` | 6 to 31 |
| A plan, or a question with several parts | `+decomposed`, `+least_to_most` | one per part, plus 2 |
| Both sides of a decision | `+debate` | 10 |
| To compare several ways into a puzzle | `+tot`, `+mcts` | up to 16, and 41 |
| To question the assumptions, or borrow an idea from another field | `+socratic`, `+analogical` | 16, and 4 |
| The model to choose for you | `+meta` | 1, plus the chosen strategy |

What each one does, its settings and the paper it comes from: [docs/strategies.md](docs/strategies.md). To see one at work
before you install anything, open the [recorded runs](https://jasperan.github.io/agent-reasoning/), mistakes included.

## Does it help?

It depends on the question and on what you compare with. The fair thing to beat is the model's own thinking, which Ollama
turns on by default for `qwen3.5:4b`. On 1,000 short questions, `+auto` was as accurate as that with 47% fewer tokens, and no
strategy clearly beat it.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="benchmarks/charts/accuracy-vs-tokens-dark.svg">
  <img src="benchmarks/charts/accuracy-vs-tokens-light.svg" width="830" alt="Accuracy against tokens per question on 1,000 questions. Direct answer with thinking off 83.0% at 248 tokens, Chain of Thought 85.2% at 690, +auto 88.0% at 1,239, the model's own thinking 87.2% at 2,353, Self-Consistency 87.5% at 3,140, MCTS 84.4% at 18,057.">
</picture>

| One model, 1,000 questions | All | Tokens | Knowledge (MMLU) | Science (ARC) | Maths (GSM8K) | Common sense (HellaSwag) |
|---|--:|--:|--:|--:|--:|--:|
| `+auto`, answer and check | 88.0% | 1,239 | **82.4%** | **94.0%** | 94.4% | 81.2% |
| `+consistency`, five answers and a vote | 87.5% | 3,140 | **81.6%** | **93.6%** | 94.4% | 80.4% |
| The model's own thinking | 87.2% | 2,353 | **81.6%** | **92.4%** | 93.2% | 81.6% |
| `+cot`, step by step | 85.2% | 690 | **78.8%** | **93.2%** | 90.8% | 78.0% |
| `+mcts`, tree search | 84.4% | 18,057 | **78.0%** | 90.8% | 89.2% | 79.6% |
| `+standard`, one call, thinking off | 83.0% | 248 | 70.4% | 88.0% | 92.8% | 80.8% |

<sub>250 questions per set. Bold: clearly better than `+standard` on that set (p < 0.05). Tokens are per question, prompt included.</sub>

- **Knowledge and science: working it out helps.** These questions ask for a single letter, so `+standard` answers at once.
  `+auto`, `+consistency`, `+cot` and thinking all gain 4 to 12 points.
- **Maths and common sense: no clear gain.** The maths prompt already asks every method to solve the problem step by step.
- **The caveat:** 23 of the 1,000 thinking replies did not finish within 15,900 tokens and count as wrong. Where thinking did
  finish, `+auto` used 41% fewer tokens, not 47%, and was 1.1 points behind. That gap is within noise, as is its 0.8-point
  lead over all questions (p = 0.41).
- **The other eight strategies we measured**, on 400 questions, do not clearly beat even `+standard`. Four were not in
  these runs. [All scores](docs/results.md).
  [A quick check](benchmarks/SMALL_MODELS.md#all-16-strategies-and-the-direct-answer) covers all 16, with 30 questions each.

So use a strategy to choose how the model reasons, request by request: for fewer tokens than thinking, for steps you can read,
or to compare several ways in on your own questions.

**What this does not tell you.** It is Qwen3.5-4B on short questions, so nothing here is about writing, planning or research
with tools. vLLM served the model, not Ollama, whose default download is a compressed build (Q4_K_M), so your scores can
differ. The two prompts, all tables and every reply are in [docs/results.md](docs/results.md).

### One that Ollama cannot run

[Muse-Glimmer 1.5 30B](https://huggingface.co/oracomputing/Muse-Glimmer-1.5-30B-Ora-1.9bpw-OR) is not a GGUF file, so Ollama
cannot load it. With its own OpenAI-compatible server running (ExLlamaV3 through TabbyAPI, about 8.7 GB of free GPU memory),
the gateway lists it as `muse-glimmer` beside the Ollama models, and `muse-glimmer+cot` and the other strategies work the
same way. It always thinks before it answers. Start the server with `--served-model-name muse-glimmer --port 8020
--disable-auth true --max-seq-len 32768` on 127.0.0.1, or the model page's own command gives a 401.
[How to use it](docs/gateway.md#muse-glimmer).

### Small models that fit in 8 GB

`qwen3.5:4b` is the default. Any Ollama model that chats can be used, with one exception below the table. 50 questions per
score, so small gaps are ties. "Direct" is one call with the model's own thinking off. The maths prompt asks for the steps
either way, the knowledge prompt only for a letter:

| Model | GPU memory | Tokens/s | Maths, direct | Maths, `+cot` | Knowledge, direct | Knowledge, `+cot` |
|---|--:|--:|--:|--:|--:|--:|
| `qwen3.5:4b` | 4.4 GB | 105 | 46/50 | 46/50 | 31/50 | 35/50 |
| `nemotron-3-nano:4b` | 3.3 GB | 131 | 47/50 | 47/50 | 24/50 | 33/50 |
| `gemma4:e4b` | 5.0 GB | 215 | 46/50 | 47/50 | 29/50 | 36/50 |
| `ornith-1.5:9b` | 7.0 GB | 72 | 48/50 | 44/50 | 22/50 | 37/50 |
| `qwen3.5:9b` | 7.0 GB | 67 | 47/50 | 47/50 | 32/50 | 40/50 |

Measured on 31 December 2026 on an NVIDIA A10. GPU memory is at a 16K context. Tokens/s is the best case, one short prompt
at an 8K context on a GPU with little else to do. With another job on it, `qwen3.5:4b` fell to between 56 and 93. Avoid
`lfm2.5:8b`, which cannot stop thinking and breaks strategies that score their own steps. Two more models, thinking mode
and all strategies:
[Which small model should I use?](benchmarks/SMALL_MODELS.md)

## Terminal UI

Watch a strategy work step by step, race all of them on one question, or put two side by side and let the model judge.

<img src="assets/tui-tree.gif" width="838" alt="The terminal UI running qwen3.5:4b+tot on the two-jug puzzle. Ten branches appear with scores from 0 to 1, four are crossed out, the chosen path turns amber and the answer arrives: exactly 4 gallons.">

<sub>Tree of Thoughts on `qwen3.5:4b`. A real run of 211 seconds on a busy GPU, played in 17.</sub>

From the clone, with [Go](https://go.dev/dl/) 1.26 or newer:

```bash
cd tui
go build -o agent-tui .
./agent-tui
```

It starts the gateway for you and stops it when you quit. Keys, screens and settings are in
[docs/terminal.md](docs/terminal.md), together with `agent_cli.py`, a plainer menu that needs no Go.

## Python

The same model names work without the gateway:

```python
from agent_reasoning import ReasoningInterceptor

client = ReasoningInterceptor()
reply = client.generate(model="qwen3.5:4b+consistency", prompt="What is 15% of 240?")
print(reply["response"])   # the answer
print(reply["thinking"])   # the steps
```

Or use a strategy directly, with its settings, a limit on model calls, and what it cost:

```python
from agent_reasoning.agents import ToTAgent

agent = ToTAgent(model="qwen3.5:4b", width=2, depth=2, max_calls=6)
result = agent.solve("Measure exactly 4 gallons with a 3-gallon and a 5-gallon jug.")
print(result.answer)
print(result.calls, "calls,", result.completion_tokens, "tokens")
```

Streaming, chat, options, errors and a remote Ollama: [docs/python.md](docs/python.md).

## How it differs from OptiLLM

[OptiLLM](https://github.com/algorithmicsuperintelligence/optillm) also picks a technique by model name (`moa-gpt-4o-mini`),
and it came first. It has more than 20 techniques and works with OpenAI, Anthropic, Google and other providers. Choose it for
hosted models, or to combine techniques. Its README lists eight approaches for Ollama, because the others need several samples
per request.

agent-reasoning is made for local models on Ollama. It answers Ollama's own API as well as OpenAI's, no strategy needs
anything Ollama lacks, the steps arrive apart from the answer while the model writes them, and a terminal UI runs strategies
side by side on your question.

## Add a strategy

A strategy is one class with one generator. It yields `text` events for the steps and ends with one `final` event, the
answer:

```python
from agent_reasoning.agents.base import BaseAgent
from agent_reasoning.visualization.models import StreamEvent


class NotesAgent(BaseAgent):
    def _reason(self, query):
        notes = ""
        if self._reserve(keep=1):  # one call to explore, leaving one for the answer
            notes = "".join(self.client.generate(f"Take short notes on: {query}"))
            yield StreamEvent(event_type="text", data=notes)
        self._reserve()
        answer = "".join(self.client.generate(f"Question: {query}\nNotes: {notes}\nAnswer:"))
        yield StreamEvent(event_type="final", data=answer)
```

1. Put it in `src/agent_reasoning/agents/`.
2. Add it to `AGENT_MAP` in `src/agent_reasoning/agents/__init__.py`. The key is the suffix.
3. Run `uv run pytest tests/test_strategy_contract.py`, which checks every strategy in the map.
4. Describe it in `src/agent_reasoning/agent_metadata.py`, for model lists and the terminal UI, and in `AGENT_DESCRIPTIONS` in
   `agent_cli.py`, for the command line menu.

Then run `uv run ruff check --fix .`, `uv run ruff format .` and `uv run --extra server --with httpx pytest`, and open a pull request.

## Troubleshooting

| You see | Do this |
|---|---|
| `model 'qwen3.5:4b' not found` | `ollama pull qwen3.5:4b` |
| `Could not reach Ollama`, or `Connection refused` | Start Ollama, or [point the gateway at another machine](docs/gateway.md#ollama-on-another-machine) |
| `The gateway needs the server extra` | `pip install "agent-reasoning[server]"` |
| `reached its token limit before writing an answer` | The model spent the whole reply thinking. Leave `think` off, or raise `num_predict` and `num_ctx` in `options` |
| Plain `qwen3.5:4b` stops without an answer | Its thinking filled the context, which can be as small as 4,096 tokens by default. Raise `num_ctx` in `options`, or start Ollama with a larger `OLLAMA_CONTEXT_LENGTH` |
| Long waits | Look at the calls column above. `+auto` and `+cot` are the quick ones |
| Wrong answers | Try `+consistency`, the model's own thinking, or a [9B model](benchmarks/SMALL_MODELS.md) |

## More

- [When is it worth thinking harder?](notebooks/agent_reasoning_oracle_memory.ipynb), a notebook: an agent remembers which
  strategy worked on practice questions and uses that to choose on new ones.
- [Every strategy, step by step](notebooks/agent_reasoning_demo.ipynb), an older notebook.
- [Changelog](CHANGELOG.md) · [Slides](https://jasperan.github.io/agent-reasoning/slides/) · [Issues](https://github.com/jasperan/agent-reasoning/issues)

MIT licensed, see [LICENSE](LICENSE). Made by [jasperan](https://github.com/jasperan)
([LinkedIn](https://linkedin.com/in/jasperan)).

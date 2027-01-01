# Changelog

Versions follow [Semantic Versioning](https://semver.org/). Dates are those of the release on
[PyPI](https://pypi.org/project/agent-reasoning/).

## 1.3.1 - 2027-01-01

### Fixed

- `+cot` no longer repeats its steps in the answer when the model closes with "Conclusion:" instead of "Final Answer:". This
  covers questions about an amount, such as "how long" or "how much", and conclusions of one line with a number. Other replies
  that close this way still come back whole, so that no text is lost.
- The slides have an icon. Browsers asked for a missing `/favicon.ico`.

### Changed

- README's first example uses `+auto`. With `+cot`, the model got that question wrong in 2 of 21 runs.

## 1.3.0 - 2027-01-01

### Fixed

- **Tree of Thoughts explores the options the model wrote.** The opening sentence of a reply counted as the first option, and
  an option that mentioned another one was cut in two, so the real second option was often dropped. On 400 recorded questions
  the old code lost 952 of 1,636 second options.
- **Decomposition gives every sub-task the question.** A sub-task was solved without it, so a step such as "Find the total" had
  no numbers to work with.
- **Least-to-Most and Decomposition keep their lists whole.** The sentence that introduces a list no longer counts as its first
  item, lines under an item stay with it, and prose around the list is dropped.
- Chain of Thought sends each step once. Every step used to repeat the ones before it.
- **The `ollama` command works against the gateway**, as in `OLLAMA_HOST=localhost:8080 ollama run qwen3.5:4b+cot`. The gateway
  did not answer the first request that command makes, so it stopped there.
- A pip install saves the Ollama address in the user's config folder, not inside the environment.
- `+react` searches for real. Wikipedia refused its searches, failed searches looked like empty ones, and some questions got a
  built-in text instead of a result. A failed search now says so, and Wikipedia is searched when DuckDuckGo refuses.
- **Security: web pages cannot start a strategy on any route.** A browser request that is not JSON gets a 422, and one under a
  foreign host name a 403. The browser itself stops JSON from another site. `/api/generate_structured` and `/api/debug` did not
  check before, so a page open in your browser could have started a strategy.
- Asked for a piece of writing, `+auto`, `+cot`, `+consistency` and `+react` return the text far more often. They used to return
  only the closing line in many runs. It can still happen, and the full text is then in the steps. For writing,
  `+cot` is the better choice; `+auto` is for questions that have an answer.
- `+react` returns everything it wrote when it runs out of steps. That can include more than one version.
- `+recursive` adds the program when its answer only announces one.
- `+auto` and `+consistency` count "2 hours and 35 minutes" and "2 hours 35 minutes" as the same answer.
- `agent-reasoning-server` says what to install when the server extra is missing.
- The command line menu offers every strategy and shows whole answers. Steps were cut at 300 characters, and most strategies
  never printed their answer.
- Terminal UI: the server and Ollama settings in its config file are used, strategy settings reach the visual view, the
  debugger advances one step at a time instead of one token, choices made in the guide and in the session list reach the chat,
  saving works in the arena, the clock runs while the model thinks, closing the window stops the gateway, and tokens per second no
  longer count calls whose text is not shown.
- The installer's `PROJECT_DIR` example works, and it ends with the next steps. It stops before writing into a folder that holds
  something else.

Accuracy published for Tree of Thoughts, Decomposition and Least-to-Most before these fixes does not describe them any more.
Measured again on 400 questions, they score 81.0%, 81.5% and 78.5%. A direct answer scores 81.8%, so none of the three clearly
beats it. See [the results](docs/results.md#the-same-400-questions-after-the-fixes).

### Changed

- Strategies return the steps and the answer separately, and the answer once. `+cot` used to repeat its whole working as the
  answer.
- The gateway forwards more of Ollama's routes: `/api/embeddings` and OpenAI's embeddings, completions, responses and messages.
- An unknown setting, or a value of the wrong type, gets a 400 that names it. It used to be ignored, or fail with a 500.
- If you reach the gateway by a public domain name, start it with that name in `--host` or `AGENT_REASONING_HOST`.
- Every strategy has one name in the gateway, the menu, the terminal UI and the project page.
- The terminal UI has new screens in one palette. They wrap text instead of clipping it and fit an 80x24 window.
- The [project page](https://jasperan.github.io/agent-reasoning/) plays back recorded runs of every strategy, mistakes included.
  It used to show scripted examples.
- README is rewritten. Reference material moved to [docs/](docs/).

### Added

- The graded answer and the reply behind every number in the accuracy charts, in
  [benchmarks/charts/data/](benchmarks/charts/data/), and the script that draws the charts from them.
- Scores for `+auto` and the model's own thinking on the same 1,000 questions. `+auto` is as accurate, 88.0% against 87.2%, with
  47% fewer tokens, or 41% fewer on the questions where thinking finished. See [the caveat](docs/results.md#1000-questions).
- A logo, a social card and ten [slides](https://jasperan.github.io/agent-reasoning/slides/).

### Removed

- README's latency and throughput charts. They were labelled `qwen3.5:9b` but showed `gemma3:latest`.

## 1.2.0 - 2027-01-01

- The default model is `qwen3.5:4b`, with the model's own thinking off and a 16K context.
- New guide with raw results: [Which small model should I use?](benchmarks/SMALL_MODELS.md)
- The benchmark uses the configured Ollama host, never restarts Ollama, and fails when nothing was graded.
- Terminal UI: fixed a crash at launch. Every letter can be typed in the question.

## 1.1.2 - 2026-12-28

Includes 1.1.0 and 1.1.1, which were not published on PyPI.

- `+auto` answers directly, checks itself once, and votes only when the two disagree. It used to be another name for `+meta`.
- Every strategy returns its final answer apart from its trace, with the number of calls and tokens it used.
- The gateway gained `/api/chat`, `/v1/chat/completions`, `"stream": false` and a list of the models that are installed.
- `max_calls` works in every strategy, which still answers when the limit is reached.
- A failed Ollama request raises `OllamaError`. The error used to be returned as if the model had written it.
- Strategy settings that were accepted and ignored now work, among them the width and depth of Tree of Thoughts.
- The client waits up to 600 seconds for a request that Ollama has queued.

## 1.0.0 to 1.0.7 - 2026-01-21

First releases.

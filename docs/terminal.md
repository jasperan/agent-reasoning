# In the terminal

Two programs, both run from a [clone](../README.md#install-and-ask): a full-screen UI in Go, and a menu in Python. One command
clones the repository and installs its Python packages, with or without uv:

```bash
curl -fsSL https://raw.githubusercontent.com/jasperan/agent-reasoning/main/install.sh | bash
```

To choose the folder, end it with `| PROJECT_DIR=/opt/agent-reasoning bash`.

## Terminal UI

Needs [Go](https://go.dev/dl/) 1.26 or newer, and `uv sync --extra server` in the repository.

```bash
cd tui
go build -o agent-tui .
./agent-tui
```

It starts the gateway on port 8080 and stops it when you quit.

<img src="../assets/tui-chat.svg" width="838" alt="The chat screen: strategies on the left, a Chain of Thought answer in numbered steps on the right, time and tokens at the bottom.">

| Screen | What it is for |
|---|---|
| Chat | One strategy, one question, with its steps drawn as they arrive: a tree, a vote, drafts and scores |
| Arena | Every strategy on the same question, side by side |
| Head-to-head | Two strategies on one question. The model can judge the two answers |
| Debugger | One step at a time, with what the strategy knows at that point |
| Benchmarks | The result files in `benchmarks/`, as charts |
| Sessions | Earlier runs: read, filter, ask again, export to Markdown in `data/exports/` |
| Strategy guide | What each strategy does and what it costs |

<img src="../assets/tui-arena.svg" width="838" alt="The arena: 16 strategies and the direct answer on one question, in a grid. Twelve have finished, and most of them show 5 cents for the ball.">

<sub>The arena, 12 of 17 finished. All of them share one GPU here, so the times are not the speed of a strategy.</sub>

<img src="../assets/tui-duel.svg" width="838" alt="Head-to-head: a direct answer and Chain of Thought side by side on the same question, each with its time, tokens and speed.">

<img src="../assets/tui-debugger.svg" width="838" alt="The debugger, paused at step 2 of a Chain of Thought run, with the event behind that step on the right.">

These are real runs of `qwen3.5:4b` on a GPU that was busy with other work.

The bottom line shows the keys that work where you are. In the chat:

| Key | In the strategy list |
|---|---|
| `↑` `↓` or `j` `k`, `Enter` | choose a strategy or a screen |
| `Tab` | go to the question, and back |
| `v` | switch between the drawn steps and the raw text |
| `p` | settings of this strategy |
| `d` | debug the last question |
| `S` | sessions |
| `q` | quit |

While you type a question, `Enter` asks it, `Ctrl+G` suggests a strategy for it and `Ctrl+C` quits. `Esc` stops an answer.

### Settings

Optional, in `~/.config/agent-reasoning/config.yaml`. These are the defaults:

```yaml
server:
  port: 8080
  auto_start: true
  start_timeout: 10s
ollama:
  url: http://localhost:11434
defaults:
  model: qwen3.5:4b
  visualization: true
ui:
  sidebar_width: 22
  metrics_bar: true
sessions:
  auto_save: true
  directory: data/sessions
```

Without an `ollama.url` here, the address in the repository's `config.yaml` is used, so a remote Ollama is set once.

## Command line menu

No Go needed.

```bash
uv run python agent_cli.py                  # the menu
uv run python agent_cli.py --agents         # what each strategy does
uv run python agent_cli.py --head-to-head   # two strategies on one question
uv run python agent_cli.py --arena          # all of them on one question
uv run python agent_cli.py --benchmark      # speed and accuracy tests
```

Chats are saved in `data/sessions/`.

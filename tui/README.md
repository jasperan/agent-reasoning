# Terminal UI

A full-screen terminal interface for the strategies, in Go with [Bubble Tea](https://github.com/charmbracelet/bubbletea).
Ask one question and watch its steps, race every strategy on it, compare two, or step through a run.

It needs [Go](https://go.dev/dl/) 1.26 or newer, and [Ollama](https://ollama.com/) with a model. From the root of the repository:

```bash
uv sync --extra server
ollama pull qwen3.5:4b
cd tui
go build -o agent-tui .
./agent-tui
```

It starts the gateway and stops it when you quit. The model menu lists what the gateway has, Ollama models and
Muse-Glimmer while its server runs. Screens, keys and settings are in [docs/terminal.md](../docs/terminal.md).

## Working on it

```bash
go vet ./... && go test ./...
```

| Folder | What is in it |
|---|---|
| `internal/views/` | one file per screen |
| `internal/viz/` | how each strategy's steps are drawn |
| `internal/ui/` | shared parts: frame, sidebar, text wrapping, colours |
| `internal/client/`, `internal/server/` | talking to the gateway, and starting it |

The pictures in the documentation are recorded from the real program. [assets/tui-capture.py](../assets/tui-capture.py) says how.

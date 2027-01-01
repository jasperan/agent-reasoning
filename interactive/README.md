# Project page

The public page at https://jasperan.github.io/agent-reasoning/. A push to `main` that touches this folder deploys it.

```bash
npm ci
npm run dev      # http://localhost:3000
npm run lint
npm run build    # static files in out/
```

To look at the built site under its real path:

```bash
npm run build && npm run preview   # http://localhost:4173/agent-reasoning/
```

## Where the content comes from

| File | Made by |
|---|---|
| `data/runs/*.json`, `data/strategies.json` | `uv run python interactive/scripts/record_runs.py`, with Ollama running |
| `data/hero.json` | 20 replies from the gateway, five per name, to the request stored in the file. The first example on the page and in the deck |
| `data/results.json` | `python interactive/scripts/build_results.py`, from `benchmarks/charts/data/` |
| `explorer/strategies.ts` | by hand; the build fails if it and `AGENT_MAP` list different strategies |
| `public/social-card.png`, `public/wordmark.svg`, `app/icon.svg`, `app/favicon.ico`, `app/apple-icon.png` | copied from `assets/brand/` |
| `public/media/loop.mp4`, `loop.png` | the silent loop from the launch film and its first frame; without the video the section does not appear |
| `public/media/tui-wide.*`, `tui-narrow.*` | `interactive/scripts/build_terminal.sh`, from `assets/tui-tree.gif`; the terminal section needs both videos |

The model output on the page is recorded, never written by hand. Record again after changing a strategy.
`public/slides/index.html` is the deck, written by `docs/slides/build.py` and served at `/slides/`.
`public/interactive/index.html` sends the old `/interactive/` address to the page.

# The gateway

`agent-reasoning-server` speaks the Ollama and OpenAI chat APIs. A model name with a `+strategy` runs that strategy. Any
other name is forwarded to Ollama unchanged.

```bash
agent-reasoning-server                 # http://localhost:8080
agent-reasoning-server --port 9000
```

From a clone: `uv sync --extra server`, then `uv run agent-reasoning-server`.

## The ollama command

```bash
OLLAMA_HOST=localhost:8080 ollama run qwen3.5:4b+auto "What is 15% of 240?"
```

The steps print under "Thinking...", then the answer.  Without a question, `ollama run` opens a chat. `list`, `ps`, `show` and
`stop` work too. This needs 1.3.0 or newer: the gateway in 1.2.0 turns the `ollama` command away.

## Endpoints

| Path | With `+strategy` | Without |
|---|---|---|
| `POST /api/generate` | answer in `response`, steps in `thinking` | forwarded |
| `POST /api/chat` | answer in `message.content`, steps in `message.thinking` | forwarded |
| `POST /v1/chat/completions` | answer in `content`, steps in `reasoning_content` | forwarded |
| `GET /api/tags`, `GET /v1/models` | every installed model, followed by its `+strategy` names | |
| `POST /api/show` | details of the model behind the name, with `completion` as its only capability | forwarded |
| `POST /api/pull` | downloads the model behind the name | forwarded |
| `POST /api/embed`, `/api/embeddings`, `/v1/embeddings`, `/v1/completions`, `/v1/responses`, `/v1/messages` | 400: strategies do not run here | forwarded |
| `GET /api/ps`, `GET /api/version`, `GET /v1/models/<name>` | | forwarded |
| `GET /api/agents` | strategies with their descriptions and settings | |

Other Ollama routes, such as deleting, copying, creating and pushing models, are not forwarded. Send those to Ollama itself.

Chat:

```bash
curl -s localhost:8080/api/chat -d '{
  "model": "qwen3.5:4b+cot",
  "messages": [{"role": "user", "content": "Why is the sky blue?"}],
  "stream": false
}'
```

OpenAI format:

```bash
curl -s localhost:8080/v1/chat/completions -d '{
  "model": "qwen3.5:4b+cot",
  "messages": [{"role": "user", "content": "Why is the sky blue?"}]
}'
```

With `+cot`, the answer is the part where the model states it, such as `#### 42` or `Final Answer: 42`. If it never does, or if you
asked for a text, a list or code, the whole reply is the answer. The gateway can miss such a request. For questions such as "how
long" or "how much", one line with a number under `Conclusion:` counts as the answer too. With `+auto`, the answer is
the closing line if two replies agree on a value or a name, and the whole reply otherwise. If `response` holds only a closing line,
the full text is in `thinking`.

A strategy works on one question. In a conversation, the earlier messages are put in front of the last one as context.

## Streaming

`/api/generate` and `/api/chat` stream unless you send `"stream": false`, as in Ollama. The steps arrive first in
`thinking`, then the answer. `/v1/chat/completions` streams when you send `"stream": true`.

For a client that shows only `response`, send `"trace": true` to `/api/generate`. The steps then stream as the response.

## Strategy settings

Put them in `parameters`. `GET /api/agents` and [strategies.md](strategies.md) list what each strategy takes.

```bash
curl -s localhost:8080/api/generate -d '{
  "model": "qwen3.5:4b+consistency",
  "prompt": "What is 15% of 240?",
  "parameters": {"samples": 3},
  "stream": false
}'
```

`"parameters": {"max_calls": 5}` limits the model calls of any strategy. It then answers with what it has.

## Model options

`system`, `options` and `think` are passed on to Ollama. Strategies set three defaults of their own, which override the
server's and the Modelfile's values: `think` off, `num_ctx` 16384 and `num_predict` 2048. Set them in the request to change
that. If you turn `think` on, raise `num_predict` as well, because thinking counts against it.

## Muse-Glimmer

[Muse-Glimmer 1.5 30B](https://huggingface.co/oracomputing/Muse-Glimmer-1.5-30B-Ora-1.9bpw-OR) is an optional model that
Ollama cannot run: it is not a GGUF file. It needs its own OpenAI-compatible server, ExLlamaV3 through TabbyAPI, and about
8.7 GB of free GPU memory. While that server answers at `http://127.0.0.1:8020/v1`, the gateway lists `muse-glimmer` with
every strategy beside the Ollama models. You can also name it without waiting for the list:

Start the server on 127.0.0.1 with the name and port this option expects, and without a login: the command on the model
page leaves auth on and serves another port and model name, so a client gets a 401. TabbyAPI's `./start.sh` takes the
same options as `main.py`:

```bash
./start.sh --model-name Muse-Glimmer-1.5-30B-Ora-1.9bpw-OR/exllamav3 --cache-size 65536 \
  --use-generation-config true \
  --served-model-name muse-glimmer --port 8020 --disable-auth true --max-seq-len 32768
```

Keep it on 127.0.0.1: with auth off, anything that can reach the port can use the model and its admin pages.

```bash
curl -s localhost:8080/api/chat -d '{
  "model": "muse-glimmer+cot",
  "messages": [{"role": "user", "content": "Why is the sky blue?"}],
  "stream": false
}'
```

- A name without `+strategy` on `/v1/chat/completions` goes to the Muse-Glimmer server as it is, so tools and `response_format`
  work. On `/api/generate` and `/api/chat` it answers directly, like `+standard`.
- The model always thinks first, and the thinking comes apart from the answer, as `reasoning_content` or `thinking`. Strategies
  get the answer only.
- Thinking counts against `max_tokens`. Strategies ask for 8,192, and leave the sampling values and their own short limits
  out. `reasoning_effort` is `low` unless you send `think: "medium"` or set `reasoning_effort` on `/v1/chat/completions`.
- A reply that used up `max_tokens` while thinking has no answer. The gateway answers 502, or an error line in the stream,
  that says so.
- It is text-only. Images are refused, and there are no embeddings.
- The speed and accuracy benchmarks in `benchmarks/` run against Ollama only.

The address is `AGENT_REASONING_MUSE_URL` for one run, or `muse.url` in `config.yaml`:

```yaml
muse:
  url: http://192.168.1.100:8020/v1
```

## Ollama on another machine

```bash
agent-reasoning-server --ollama-host http://192.168.1.100:11434
```

The address is saved and used the next time too. Pass `http://localhost:11434` to go back. In a clone it goes to
`config.yaml`, in a pip install to `~/.config/agent-reasoning/ollama.yaml`. In a clone you can also write the file yourself:

```bash
cp config.yaml.example config.yaml
```

```yaml
ollama:
  host: http://192.168.1.100:11434
```

From 1.3.0 on, the `AGENT_REASONING_OLLAMA_HOST` variable sets the address for one run and saves nothing. `--ollama-host` wins
over it.

## Errors

| Status | Meaning |
|---|---|
| 400 | unknown strategy, unknown setting or a value of the wrong type, no user message, a request that is not valid, or something strategies cannot do: your own `tools`, images, a `format` |
| 403 | the request uses a public host name that the gateway was not started with |
| 422 | a browser sent the request without `Content-Type: application/json` |
| 502 | Ollama could not be reached, or refused the request |

The body is `{"error": "..."}` and says what to do where it can. Once a stream has started, an error arrives as its last line.

## Security

The gateway has no login, and `+recursive` runs Python written by the model. It listens on 127.0.0.1 only. `--host`, or the
`AGENT_REASONING_HOST` variable, opens it to other machines: do that only on a network where you would hand everyone a shell.

A page on another site cannot start a strategy, for three reasons:

- A request from a browser must be JSON. Anything else gets a 422.
- JSON from another site is stopped by the browser. It asks the gateway for permission first, and the gateway never
  gives it. The gateway does not check the `Origin` header itself.
- A public domain name that points at your machine gets a 403.

If you reach the gateway by a public domain name, start it with that name in `--host` or `AGENT_REASONING_HOST`. IP addresses,
`localhost`, names without a dot and local endings such as `.local` always work.

`+react` sends its search terms to the web.

# The gateway

`agent-reasoning-server` speaks the Ollama and OpenAI chat APIs. A model name with a `+strategy` runs that strategy. Any
other name is forwarded to Ollama unchanged.

```bash
agent-reasoning-server                 # http://localhost:8080
agent-reasoning-server --port 9000
```

From a clone: `uv sync --extra server`, then `uv run agent-reasoning-server`.

## Endpoints

| Path | With `+strategy` | Without |
|---|---|---|
| `POST /api/generate` | answer in `response`, steps in `thinking` | forwarded |
| `POST /api/chat` | answer in `message.content`, steps in `message.thinking` | forwarded |
| `POST /v1/chat/completions` | answer in `content`, steps in `reasoning_content` | forwarded |
| `GET /api/tags`, `GET /v1/models` | every installed model, followed by its `+strategy` names | |
| `POST /api/show` | details of the model behind the name | forwarded |
| `POST /api/embed`, `GET /api/ps`, `GET /api/version` | | forwarded |
| `GET /api/agents` | strategies with their descriptions and settings | |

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

## Ollama on another machine

```bash
agent-reasoning-server --ollama-host http://192.168.1.100:11434
```

The address is saved and used the next time too. Pass `http://localhost:11434` to go back. In a clone it goes to `config.yaml`, which you can also write yourself:

```bash
cp config.yaml.example config.yaml
```

```yaml
ollama:
  host: http://192.168.1.100:11434
```

## Errors

| Status | Meaning |
|---|---|
| 400 | unknown strategy, no user message, or a strategy combined with your own `tools` |
| 502 | Ollama could not be reached, or refused the request |

The body is `{"error": "..."}` and says what to do where it can. Once a stream has started, an error arrives as its last line.

## Security

The gateway has no login, and `+recursive` runs Python written by the model. It listens on 127.0.0.1 only. `--host`, or the
`AGENT_REASONING_HOST` variable, opens it to other machines: do that only on a network where you would hand everyone a shell.
`+react` sends its search terms to the web.

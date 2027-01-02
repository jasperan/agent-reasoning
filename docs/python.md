# Python

`pip install agent-reasoning` is enough; the gateway is not needed.

## The client

`ReasoningInterceptor` has the `generate` and `chat` calls of an Ollama client and understands `+strategy` names.

```python
from agent_reasoning import ReasoningInterceptor

client = ReasoningInterceptor()
reply = client.chat(
    model="qwen3.5:4b+cot",
    messages=[{"role": "user", "content": "What is 15% of 240?"}],
)
print(reply["message"]["content"])   # the answer
print(reply["message"]["thinking"])  # the steps
```

Stream it, and the steps arrive in `thinking` before the answer arrives in `response`:

```python
for chunk in client.generate(model="qwen3.5:4b+cot", prompt="What is 15% of 240?", stream=True):
    print(chunk.get("thinking") or chunk["response"], end="", flush=True)
```

`system`, `options` and `think` are passed to Ollama. Strategies set `think=False`, `num_ctx=16384` and `num_predict=2048`
unless you say otherwise:

```python
client.generate(
    model="qwen3.5:4b+cot",
    prompt="What is 15% of 240?",
    options={"num_predict": 4096, "temperature": 0.2},
)
```

An unknown strategy raises `UnknownStrategyError` from `agent_reasoning.interceptor`. A request that Ollama refuses or never
receives raises `OllamaError` from `agent_reasoning.client`.

`muse-glimmer` works here too, when its own server runs. The client tells the two apart by the model name;
[the gateway page](gateway.md#muse-glimmer) says how to start it.

## Strategies directly

Each strategy is a class in `agent_reasoning.agents`. `solve` returns the answer, the trace and what it cost:

```python
from agent_reasoning.agents import ConsistencyAgent

result = ConsistencyAgent(model="qwen3.5:4b", samples=3).solve("What is 15% of 240?")
print(result.answer, result.calls, result.prompt_tokens, result.completion_tokens)
```

`result.steps` is the working without the answer, and `result.trace` is everything.

`stream` yields the trace as text while it is written:

```python
from agent_reasoning.agents import RefinementLoopAgent

agent = RefinementLoopAgent(model="qwen3.5:4b", score_threshold=0.9, max_iterations=3)
for chunk in agent.stream("Explain DNS in three sentences."):
    print(chunk, end="", flush=True)
```

`max_calls` limits the model calls of any strategy, which then answers with what it has. All settings are in
[strategies.md](strategies.md#settings).

## Ollama on another machine

```python
client = ReasoningInterceptor(host="http://192.168.1.100:11434")
agent = ConsistencyAgent(model="qwen3.5:4b", base_url="http://192.168.1.100:11434")
```

`set_ollama_host(url)` from `agent_reasoning` saves the address for every later run on this machine.

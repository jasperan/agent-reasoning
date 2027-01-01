"use client";

import { useState } from "react";
import { STRATEGIES, SUFFIXES } from "@/explorer/strategies";
import { CopyBlock } from "./CopyBlock";

const CLIENTS = [
  {
    id: "curl",
    label: "curl",
    code: (model: string) => `curl http://localhost:8080/api/chat -d '{
  "model": "${model}",
  "messages": [
    {"role": "user", "content": "Why is the sky blue?"}
  ],
  "stream": false
}'`,
  },
  {
    id: "ollama",
    label: "Ollama client",
    code: (model: string) => `from ollama import Client

client = Client(host="http://localhost:8080")
reply = client.chat(
    model="${model}",
    messages=[
        {"role": "user", "content": "Why is the sky blue?"}
    ],
)
print(reply.message.content)`,
  },
  {
    id: "openai",
    label: "OpenAI client",
    code: (model: string) => `from openai import OpenAI

client = OpenAI(
    base_url="http://localhost:8080/v1",
    api_key="unused",
)
reply = client.chat.completions.create(
    model="${model}",
    messages=[
        {"role": "user", "content": "Why is the sky blue?"}
    ],
)
print(reply.choices[0].message.content)`,
  },
  {
    id: "python",
    label: "No gateway",
    code: (model: string) => `from agent_reasoning import ReasoningInterceptor

client = ReasoningInterceptor()
reply = client.generate(
    model="${model}",
    prompt="Why is the sky blue?",
)
print(reply["response"])  # the answer
print(reply["thinking"])  # how it got there`,
  },
];

/** Same rule as parse_model in src/agent_reasoning/interceptor.py. */
function parse(model: string) {
  const at = model.indexOf("+");
  const base = at < 0 ? model : model.slice(0, at);
  const suffix = at < 0 ? "" : model.slice(at + 1).toLowerCase().trim();
  return { base, bare: at < 0, suffix: suffix || "standard", strategy: SUFFIXES[suffix || "standard"] };
}

export function Gateway() {
  const [model, setModel] = useState("qwen3.5:4b+consistency");
  const [client, setClient] = useState(CLIENTS[0].id);
  const { base, bare, suffix, strategy } = parse(model);
  const known = STRATEGIES.find((s) => s.id === strategy);
  const code = CLIENTS.find((c) => c.id === client)!.code(model.replace(/["'\\]/g, ""));

  return (
    <div className="grid gap-10 lg:grid-cols-2">
      <div className="min-w-0">
        <label className="block">
          <span className="field-label">Model name your app sends</span>
          <input
            className="select"
            value={model}
            spellCheck={false}
            autoCapitalize="none"
            autoComplete="off"
            onChange={(e) => setModel(e.target.value)}
          />
        </label>
        <div className="mt-3 flex flex-wrap gap-2" role="group" aria-label="Try a suffix">
          {["", "+cot", "+auto", "+tot", "+react", "+nope"].map((s) => (
            <button
              key={s}
              type="button"
              className="btn-mono"
              aria-pressed={model === `${base}${s}`}
              onClick={() => setModel(`${base || "qwen3.5:4b"}${s}`)}
            >
              {s || "no suffix"}
            </button>
          ))}
        </div>
        <dl className="route mt-8" aria-live="polite">
          <div>
            <dt>Your app</dt>
            <dd>sends the request to localhost:8080</dd>
          </div>
          <div className={!bare && !known ? "bad" : ""}>
            <dt>Gateway</dt>
            <dd>
              {bare
                ? "sees no + and forwards the request unchanged"
                : known
                  ? `reads ${suffix} after the + and runs ${known.name}`
                  : `answers 400: Unknown strategy '${suffix}'`}
            </dd>
          </div>
          {(bare || known) && (
            <div>
              <dt>Ollama</dt>
              <dd>
                {bare ? "answers as usual, thinking first if the model does" : `gets plain requests for ${base || "the model"}. Model calls: ${known!.calls}`}
              </dd>
            </div>
          )}
        </dl>
      </div>
      <div className="min-w-0">
        <div className="mb-3 flex flex-wrap gap-2" role="group" aria-label="Client">
          {CLIENTS.map((c) => (
            <button key={c.id} type="button" className="btn-mono" aria-pressed={c.id === client} onClick={() => setClient(c.id)}>
              {c.label}
            </button>
          ))}
        </div>
        <CopyBlock code={code} title="Request" />
        <p className="mt-4 text-sm leading-6 text-fg-2">
          The reply holds the answer. The steps are beside it, in <code>thinking</code> for Ollama clients and{" "}
          <code>reasoning_content</code> for OpenAI ones. The gateway has no login, so by default it listens on your own
          machine only.
        </p>
      </div>
    </div>
  );
}

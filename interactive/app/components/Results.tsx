"use client";

import { useState } from "react";
import results from "@/data/results.json";
import { STRATEGIES } from "@/explorer/strategies";

type Size = keyof typeof results;
type SetId = "mmlu" | "arc_challenge" | "gsm8k" | "hellaswag";
interface Row {
  id: string;
  accuracy: number;
  interval: number[];
  calls: number;
  tokens: number;
  p: number;
  p_thinking: number | null;
  sets: Record<SetId, { accuracy: number; p: number }>;
}

const LOW = 60;
const HIGH = 95;
const at = (value: number) => ((value - LOW) / (HIGH - LOW)) * 100;

const THINKING = "native_thinking";
const DIRECT = "standard";
const IN_LARGER_RUN = ["mcts", "cot"];

const SETS: { id: SetId; label: string; about: string }[] = [
  { id: "mmlu", label: "MMLU", about: "knowledge" },
  { id: "arc_challenge", label: "ARC", about: "science" },
  { id: "gsm8k", label: "GSM8K", about: "maths" },
  { id: "hellaswag", label: "HellaSwag", about: "common sense" },
];

const PROMPTS = [
  {
    title: "Maths: GSM8K, a quarter of the questions",
    text: "Solve the following math problem step by step. At the end, state the final numerical answer after '####'.",
    effect: "So even the direct answer works step by step here.",
  },
  {
    title: "Multiple choice: the other three sets",
    text: "Answer the following question by selecting the correct option (A, B, C, or D). State your answer as a single letter.",
    effect: "So the direct answer is nearly always one bare letter here, with no working.",
  },
];

const VIEWS: { size: Size; label: string; note: string }[] = [
  {
    size: "1000",
    label: "1,000 questions",
    note: "Auto and Self-Consistency are level with the model's own thinking, and all three are clearly ahead of a direct answer. Chain of Thought is too close to call against either. MCTS is clearly behind the model's own thinking.",
  },
  {
    size: "400",
    label: "Other strategies, 400",
    note: "None of these is clearly ahead of a direct answer or of the model's own thinking. Socratic and Debate are clearly behind the model's own thinking. They were designed for writing, planning and open questions, which this test does not measure. The model's own thinking was cut off at 8,192 tokens in this run.",
  },
  {
    size: "rerun",
    label: "January rerun, 400",
    note: "Bugs spoiled the first runs of these three, so they ran again in January 2027 with the bugs fixed, next to a new direct answer. Compare these rows only with each other. The model's own thinking was not run again. Release 1.2.0 does not have all the fixes.",
  },
];

const nameOf = (id: string) => {
  if (id === THINKING) return "Model's own thinking";
  if (id === DIRECT) return "Direct, thinking off";
  return STRATEGIES.find((s) => s.id === id)?.name ?? id;
};

const reading = (row: Row, rival: Row | undefined, p: number | null) => {
  if (!rival || p === null) return "not run";
  if (row.id === rival.id) return "baseline";
  if (p >= 0.05) return "too close to call";
  return row.accuracy > rival.accuracy ? "ahead" : "behind";
};

export function Results() {
  const [size, setSize] = useState<Size>("1000");
  const view = VIEWS.find((v) => v.size === size)!;
  const all: Row[] = results[size];
  const thinking = all.find((r) => r.id === THINKING);
  const direct = all.find((r) => r.id === DIRECT)!;
  const strategies = all.filter(
    (r) => r !== thinking && r !== direct && (size !== "400" || !IN_LARGER_RUN.includes(r.id)),
  );
  const rows = [...(thinking ? [thinking] : []), direct, ...strategies];
  const line = (thinking ?? direct).accuracy;

  return (
    <div>
      <div className="mb-6 flex flex-wrap gap-2" role="group" aria-label="Question set">
        {VIEWS.map((v) => (
          <button key={v.size} type="button" className="btn-mono" aria-pressed={v.size === size} onClick={() => setSize(v.size)}>
            {v.label}
          </button>
        ))}
      </div>
      <p className="mb-8 max-w-2xl leading-7 text-fg-2" aria-live="polite">{view.note}</p>
      <table className="results">
        <thead>
          <tr>
            <th scope="col">Method</th>
            <th scope="col" className="plot">
              <span>Correct, with 95% interval</span>
            </th>
            <th scope="col" className="num">Tokens</th>
            <th scope="col" className="num">Calls</th>
            <th scope="col" className="reading">Against own thinking</th>
            <th scope="col" className="reading">Against direct</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => {
            const color = r === thinking || r === direct ? "var(--accent-2)" : "var(--accent)";
            return (
              <tr key={r.id}>
                <th scope="row">{nameOf(r.id)}</th>
                <td className="plot">
                  <span className="value">{r.accuracy.toFixed(1)}%</span>
                  <span className="scale" aria-hidden="true">
                    <i className="base" style={{ left: `${at(line)}%` }} />
                    <i
                      className="range"
                      style={{
                        left: `${at(r.interval[0])}%`,
                        width: `${at(r.interval[1]) - at(r.interval[0])}%`,
                        background: color,
                      }}
                    />
                    <i className="dot" style={{ left: `${at(r.accuracy)}%`, background: color }} />
                  </span>
                </td>
                <td className="num" data-label="tokens">{r.tokens.toLocaleString("en")}</td>
                <td className="num" data-label={r.calls === 1 ? "call" : "calls"}>{r.calls}</td>
                <td className="reading" data-label="Against own thinking">{reading(r, thinking, r.p_thinking)}</td>
                <td className="reading" data-label="Against direct">{reading(r, direct, r.p)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>

      <h3 className="mb-2 mt-14 text-xl font-medium tracking-tight">It depends on the question</h3>
      <p className="mb-6 max-w-2xl leading-7 text-fg-2">
        The same rows, split by question set, {size === "1000" ? 250 : 100} questions in each.{" "}
        <span className="text-accent">↑</span> is clearly ahead of the direct answer on that set, ↓ clearly behind.
      </p>
      <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Scores by question set">
        <table className="by-set">
          <thead>
            <tr>
              <th scope="col">Method</th>
              {SETS.map((s) => (
                <th key={s.id} scope="col">
                  {s.label}
                  <span>{s.about}</span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id}>
                <th scope="row">{nameOf(r.id)}</th>
                {SETS.map((s) => {
                  const { accuracy, p } = r.sets[s.id];
                  const ahead = accuracy > direct.sets[s.id].accuracy;
                  const mark = r === direct || p >= 0.05 ? null : ahead ? "↑" : "↓";
                  return (
                    <td key={s.id} className={mark === "↑" ? "text-accent" : ""}>
                      {accuracy.toFixed(1)}
                      <span aria-label={mark ? (ahead ? "clearly ahead" : "clearly behind") : undefined}>{mark}</span>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h3 className="mb-2 mt-14 text-xl font-medium tracking-tight">What the model was asked</h3>
      <p className="mb-6 max-w-2xl leading-7 text-fg-2">
        Every method got the question inside one of two prompts. They shape the direct answer, so they shape every lead over it.
      </p>
      <div className="grid gap-6 md:grid-cols-2">
        {PROMPTS.map((prompt) => (
          <div key={prompt.title} className="panel p-5">
            <h4 className="field-label">{prompt.title}</h4>
            <p className="font-mono text-[13px] leading-6">{prompt.text}</p>
            <p className="mt-3 text-sm leading-6 text-fg-2">{prompt.effect}</p>
          </div>
        ))}
      </div>

      <p className="mt-8 max-w-2xl text-sm leading-6 text-fg-2">
        Qwen3.5-4B, served by vLLM and not by Ollama, whose smaller build of the model may score differently. The runs are from
        December 2026, except the January rerun and, in the first table, Auto and the model&apos;s own thinking, which ran in
        January 2027 on the same 1,000 questions. Thinking is off in every row but the model&apos;s own. Tokens are prompt plus reply, per
        question. The scale runs from {LOW}% to {HIGH}%, and the vertical line is the first row. &ldquo;Too close to
        call&rdquo; means a paired test gives p of 0.05 or more. ReAct, Recursive, the Refinement Pipeline and
        Meta-Reasoning are not in these runs.
      </p>
    </div>
  );
}

"use client";

import { useState } from "react";
import results from "@/data/results.json";
import { STRATEGIES } from "@/explorer/strategies";

type Size = keyof typeof results;

const LOW = 60;
const HIGH = 95;
const at = (value: number) => ((value - LOW) / (HIGH - LOW)) * 100;

const IN_LARGER_RUN = ["mcts", "cot", "native_thinking"];

const VIEWS: { size: Size; label: string; note: string }[] = [
  {
    size: "1000",
    label: "1,000 questions",
    note: "Self-Consistency leads a direct answer by 4.5 points and costs 13 times the tokens. The model's own thinking mode, with no strategy at all, is level with it for fewer tokens. The leads of Chain of Thought and MCTS are too small to call.",
  },
  {
    size: "400",
    label: "Other strategies, 400",
    note: "None of these shows a clear lead over a direct answer on short questions. They were designed for writing, planning and open questions, which this test does not measure.",
  },
  {
    size: "rerun",
    label: "January rerun, 400",
    note: "Bugs spoiled the first runs of these three, so they ran again in January 2027 with the bugs fixed. None clearly beats a direct answer. The direct answer was run again too and scored a little higher, so compare these rows only with each other. Release 1.2.0 does not have all the fixes.",
  },
  {
    size: "200",
    label: "+auto, 200",
    note: "On the same 200 questions, +auto is level with Self-Consistency at less than half the tokens. The set is small, so do not compare these scores with the other views.",
  },
];

const nameOf = (id: string) =>
  id === "native_thinking" ? "Model's own thinking" : (STRATEGIES.find((s) => s.id === id)?.name ?? id);

export function Results() {
  const [size, setSize] = useState<Size>("1000");
  const view = VIEWS.find((v) => v.size === size)!;
  const rows = results[size].filter((r) => size !== "400" || !IN_LARGER_RUN.includes(r.id));
  const direct = rows.find((r) => r.id === "standard")!;

  const reading = (r: (typeof rows)[number]) => {
    if (r.id === "standard") return "baseline";
    if (r.p >= 0.05) return "too close to call";
    return r.accuracy > direct.accuracy ? "ahead" : "behind";
  };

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
            <th scope="col">Strategy</th>
            <th scope="col" className="plot">
              <span>Correct, with 95% interval</span>
            </th>
            <th scope="col" className="num">Tokens</th>
            <th scope="col" className="num">Calls</th>
            <th scope="col">Against direct</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => {
            const base = r.id === "standard";
            const own = base || r.id === "native_thinking";
            return (
              <tr key={r.id}>
                <th scope="row">{nameOf(r.id)}</th>
                <td className="plot">
                  <span className="value">{r.accuracy.toFixed(1)}%</span>
                  <span className="scale" aria-hidden="true">
                    <i className="base" style={{ left: `${at(direct.accuracy)}%` }} />
                    <i
                      className="range"
                      style={{
                        left: `${at(r.interval[0])}%`,
                        width: `${at(r.interval[1]) - at(r.interval[0])}%`,
                        background: own ? "var(--accent-2)" : "var(--accent)",
                      }}
                    />
                    <i
                      className="dot"
                      style={{ left: `${at(r.accuracy)}%`, background: own ? "var(--accent-2)" : "var(--accent)" }}
                    />
                  </span>
                </td>
                <td className="num" data-label="tokens">{r.tokens.toLocaleString("en")}</td>
                <td className="num" data-label={r.calls === 1 ? "call" : "calls"}>{r.calls}</td>
                <td className="reading">{reading(r)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <p className="mt-6 max-w-2xl text-sm leading-6 text-fg-2">
        Qwen3.5-4B on GSM8K, MMLU, ARC-Challenge and HellaSwag, December 2026 unless marked January, served by vLLM. Tokens are prompt plus
        reply, per question. The scale runs from {LOW}% to {HIGH}%. &ldquo;Too close to call&rdquo; means a paired test gives p of 0.05 or
        more. ReAct, Recursive, the Refinement Pipeline and Meta-Reasoning are not in these runs.
      </p>
    </div>
  );
}

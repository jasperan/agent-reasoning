"use client";

import { useState } from "react";
import type { Routing } from "@/explorer/run";
import { STRATEGIES } from "@/explorer/strategies";

const nameOf = (id: string) => STRATEGIES.find((s) => s.id === id)?.name ?? id;

/** The classifier's recorded replies next to the routing table in the code. */
export function RoutingView({ routing }: { routing: Routing }) {
  const [index, setIndex] = useState(0);
  const picked = routing.queries[index];
  return (
    <div className="grid gap-8 md:grid-cols-2">
      <div className="min-w-0">
        <h4 className="field-label">Question, and what the model said</h4>
        <ul className="divide-y divide-border border-y border-border">
          {routing.queries.map((q, i) => (
            <li key={q.query}>
              <button type="button" className="row-button" aria-expanded={i === index} onClick={() => setIndex(i)}>
                <span>{q.query}</span>
              </button>
              {i === index && (
                <p className="px-2 pb-3 text-sm leading-6 text-fg-2">
                  <span className="text-accent">
                    {q.query_type}, so {nameOf(q.strategy)}.
                  </span>{" "}
                  Confidence {q.confidence.toFixed(2)}. {q.reasoning}
                </p>
              )}
            </li>
          ))}
        </ul>
      </div>
      <div className="min-w-0">
        <h4 className="field-label">Routing table</h4>
        <ul className="font-mono text-[13px]">
          {Object.entries(routing.table).map(([category, strategy]) => {
            const on = category === picked.query_type;
            return (
              <li key={category} className={`flex justify-between gap-4 rounded-sm px-2 py-1 ${on ? "bg-white/5 text-accent" : "text-fg-2"}`}>
                <span>{category}</span>
                <a href={`#${strategy}`} className="hover:underline">{nameOf(strategy)}</a>
              </li>
            );
          })}
        </ul>
      </div>
    </div>
  );
}

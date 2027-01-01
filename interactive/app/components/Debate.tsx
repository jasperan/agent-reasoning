"use client";

import { useState } from "react";
import { debateRounds, type Run } from "@/explorer/run";
import { Clamp } from "./Clamp";

export function Debate({ run }: { run: Run }) {
  const rounds = debateRounds(run);
  const [index, setIndex] = useState(0);
  const round = rounds[index];
  return (
    <div>
      <div className="mb-5 flex flex-wrap gap-2" role="group" aria-label="Round">
        {rounds.map((r, i) => (
          <button key={i} type="button" className="btn-mono" aria-pressed={i === index} onClick={() => setIndex(i)}>
            Round {i + 1}: {r.winner === "pro" ? "for" : "against"}
          </button>
        ))}
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        {(["pro", "con"] as const).map((side) => (
          <div key={side} className={`panel min-w-0 p-4 side-${side}`}>
            <h4 className="field-label flex justify-between">
              {side === "pro" ? "For" : "Against"}
              <span className="text-foreground">{side === "pro" ? round.proScore : round.conScore} / 10</span>
            </h4>
            <Clamp key={`${side}${index}`} text={round[side]} />
          </div>
        ))}
      </div>
      <div className="mt-4">
        <h4 className="field-label">Judge</h4>
        <Clamp key={index} text={round.comment} />
      </div>
    </div>
  );
}

"use client";

import { useState } from "react";
import { scoredDrafts, type Run } from "@/explorer/run";
import { Clamp } from "./Clamp";

/** Critic scores of a refinement run, with the stopping threshold as a control. */
export function Scores({ run }: { run: Run }) {
  const drafts = scoredDrafts(run);
  const loop = run.strategy === "refinement";
  const [threshold, setThreshold] = useState(0.9);
  const [picked, setPicked] = useState(0);
  const found = drafts.findIndex((d) => d.score >= threshold);
  const stop = loop && found >= 0 ? found : drafts.length - 1;
  const current = Math.min(picked, stop);
  const draft = drafts[current];

  return (
    <div>
      {loop && (
        <label className="mb-6 block max-w-sm">
          <span className="field-label flex justify-between">
            Stop at a score of <output className="text-foreground">{threshold.toFixed(2)}</output>
          </span>
          <input
            type="range"
            min={0.1}
            max={1}
            step={0.05}
            value={threshold}
            onChange={(e) => setThreshold(Number(e.target.value))}
          />
        </label>
      )}
      <ol className="flex flex-wrap items-end gap-1.5" aria-label="Critic scores">
        {drafts.map((d, i) => (
          <li key={i}>
            <button
              type="button"
              className={`score-column ${i > stop ? "after" : ""}`}
              aria-pressed={i === current}
              disabled={i > stop}
              onClick={() => setPicked(i)}
              aria-label={`${d.stage ? `${d.stage}, ` : ""}round ${i + 1}, score ${d.score.toFixed(2)}`}
            >
              <span className="track">
                <span
                  style={{
                    height: `${Math.max(3, d.score * 100)}%`,
                    background: d.score >= threshold ? "var(--accent)" : "var(--accent-2)",
                  }}
                />
                {loop && <i style={{ bottom: `${threshold * 100}%` }} />}
              </span>
              <span>{d.score.toFixed(2)}</span>
            </button>
          </li>
        ))}
      </ol>
      <p className="mt-3 text-sm text-fg-2" aria-live="polite">
        {loop
          ? found >= 0
            ? `The loop stops after ${found + 1} ${found === 0 ? "critique" : "critiques"} and ${2 * found + 2} calls.`
            : `No draft in this recording reaches ${threshold.toFixed(2)}, so the loop would go on, for up to ten rounds.`
          : "One column per critique, in order. Amber reached 0.90 and moved on to the next stage."}
      </p>
      <div className="mt-6 grid gap-4 md:grid-cols-2">
        <div className="panel min-w-0 p-4">
          <h4 className="field-label">{draft.stage ?? `Draft ${current + 1}`}</h4>
          <Clamp key={`d${current}`} text={draft.draft} />
        </div>
        <div className="panel min-w-0 p-4">
          <h4 className="field-label">Critic, score {draft.score.toFixed(2)}</h4>
          <Clamp key={`f${current}`} text={draft.feedback} />
        </div>
      </div>
    </div>
  );
}

"use client";

import { useEffect, useState } from "react";
import type { Step } from "@/explorer/run";
import { Clamp } from "./Clamp";

/** A run as numbered blocks that can be read at once or stepped through. */
export function Transcript({ steps }: { steps: Step[] }) {
  const [shown, setShown] = useState(steps.length);
  const [playing, setPlaying] = useState(false);

  useEffect(() => {
    if (!playing) return;
    const timer = setTimeout(() => {
      setShown(shown + 1);
      if (shown + 1 >= steps.length) setPlaying(false);
    }, 1400);
    return () => clearTimeout(timer);
  }, [playing, shown, steps.length]);

  const stop = (count: number) => {
    setPlaying(false);
    setShown(count);
  };

  return (
    <div>
      {steps.length > 1 && (
        <div className="mb-5 flex flex-wrap items-center gap-2">
          <button
            type="button"
            className="btn-mono"
            onClick={() => {
              if (playing) return setPlaying(false);
              if (shown >= steps.length) setShown(1);
              setPlaying(true);
            }}
          >
            {playing ? "Pause" : "Play"}
          </button>
          <button type="button" className="btn-mono" disabled={shown <= 1} onClick={() => stop(shown - 1)}>
            Back
          </button>
          <button
            type="button"
            className="btn-mono"
            disabled={shown >= steps.length}
            onClick={() => stop(shown + 1)}
          >
            Next
          </button>
          <button
            type="button"
            className="btn-mono"
            disabled={shown >= steps.length}
            onClick={() => stop(steps.length)}
          >
            Show all
          </button>
          <span className="ml-1 font-mono text-xs tabular-nums text-fg-2" aria-live="polite">
            {shown} of {steps.length}
          </span>
        </div>
      )}
      <ol>
        {steps.slice(0, shown).map((step, i) => (
          <li key={i} className={`step ${step.tone ?? ""}`}>
            <h4 className="field-label">{step.label}</h4>
            {step.note && <p className="mb-2 font-mono text-[13px] text-foreground">{step.note}</p>}
            {step.code ? (
              <pre className="code-output" tabIndex={0}>{step.text}</pre>
            ) : (
              <Clamp text={step.text} />
            )}
          </li>
        ))}
      </ol>
    </div>
  );
}

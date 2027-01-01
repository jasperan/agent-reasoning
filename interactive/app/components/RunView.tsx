"use client";

import { transcript, type Run } from "@/explorer/run";
import { Clamp } from "./Clamp";
import { Debate } from "./Debate";
import { Scores } from "./Scores";
import { Transcript } from "./Transcript";
import { Tree } from "./Tree";
import { Votes } from "./Votes";

function Body({ run }: { run: Run }) {
  switch (run.strategy) {
    case "auto":
    case "consistency":
      return <Votes run={run} />;
    case "tot":
    case "mcts":
      return <Tree run={run} />;
    case "refinement":
    case "complex_refinement":
      return <Scores run={run} />;
    case "debate":
      return <Debate run={run} />;
    case "standard":
    case "cot":
      return null;
    default:
      return <Transcript steps={transcript(run)} />;
  }
}

export function RunView({ run }: { run: Run }) {
  const direct = run.strategy === "standard" || run.strategy === "cot";
  // Self-Consistency was recorded with ten attempts so that any number can be recounted.
  const recounted = run.strategy === "consistency";
  return (
    <div>
      <dl className="mb-6 grid grid-cols-2 gap-x-8 gap-y-4 sm:grid-cols-[minmax(0,1fr)_auto_auto]">
        <div className="max-sm:col-span-2">
          <dt className="field-label">Question</dt>
          <dd className="text-[15px] leading-6 text-foreground">{run.question}</dd>
        </div>
        <div>
          <dt className="field-label">Calls</dt>
          <dd className="font-mono text-[15px] tabular-nums">{run.calls}</dd>
        </div>
        <div>
          <dt className="field-label">Tokens written</dt>
          <dd className="font-mono text-[15px] tabular-nums">{run.completion_tokens.toLocaleString("en")}</dd>
        </div>
      </dl>
      <Body run={run} />
      {!recounted && (
        <div className={direct ? "" : "mt-8 border-t border-border pt-5"}>
          <h4 className="field-label text-accent">{direct ? "Reply" : "Final answer"}</h4>
          <Clamp text={direct ? run.log[0].reply : run.answer} limit={direct ? 1400 : 380} />
          {direct && run.answer.trim() !== run.log[0].reply.trim() && (
            <div className="mt-5 border-t border-border pt-4">
              <h4 className="field-label text-accent">Your app gets this part as the answer</h4>
              <Clamp text={run.answer} limit={380} />
            </div>
          )}
        </div>
      )}
      <details className="mt-6 border-t border-border pt-4">
        <summary>The first prompt sent to Ollama</summary>
        <pre className="code-output mt-3" tabIndex={0}>{run.log[0].prompt}</pre>
      </details>
    </div>
  );
}

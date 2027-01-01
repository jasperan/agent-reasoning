"use client";

import { useState } from "react";
import { samples, verdict, type Run } from "@/explorer/run";
import { Clamp } from "./Clamp";

const MAX_VOTABLE = 80; // _MAX_VOTABLE_LENGTH in agents/parsing.py: longer replies are prose, not answers

/** Attempts and their votes. Self-Consistency can be recounted for any number of attempts. */
export function Votes({ run }: { run: Run }) {
  const all = samples(run);
  const auto = run.strategy === "auto";
  const [k, setK] = useState(auto ? all.length : Math.min(5, all.length));
  const [open, setOpen] = useState(0);
  const used = all.slice(0, k);
  // +auto's first sample is the direct answer. It is compared, but it does not vote.
  const voters = (auto ? used.slice(1) : used).filter((a) => a.key && a.key !== "Unknown" && a.key.length <= MAX_VOTABLE);

  const tally = new Map<string, { answer: string; votes: number }>();
  for (const a of voters) {
    const row = tally.get(a.key) ?? { answer: a.answer, votes: 0 };
    tally.set(a.key, { ...row, votes: row.votes + 1 });
  }
  const ranked = [...tally.entries()].sort((a, b) => b[1].votes - a[1].votes);
  const winner = ranked[0]?.[0];
  const attempt = used[Math.min(open, used.length - 1)];
  const readable = (a: string) => a.replace(/[*$`]/g, "").replace(/\^\{?\\circ\}?/g, "°");

  return (
    <div>
      {!auto && (
        <label className="mb-6 flex flex-wrap items-center gap-x-4 gap-y-2">
          <span className="field-label mb-0">Attempts counted</span>
          <input
            type="range"
            min={1}
            max={all.length}
            value={k}
            onChange={(e) => {
              setK(Number(e.target.value));
              setOpen(0);
            }}
            className="max-w-56 flex-1"
          />
          <output className="font-mono text-sm tabular-nums text-foreground">{k}</output>
        </label>
      )}
      <div className="grid gap-8 md:grid-cols-2">
        <div className="min-w-0">
          <h4 className="field-label">{auto ? "Calls, in order" : "Attempts"}</h4>
          <ol className="divide-y divide-border border-y border-border">
            {used.map((a, i) => (
              <li key={a.id}>
                <button
                  type="button"
                  className="row-button"
                  aria-pressed={attempt === a}
                  onClick={() => setOpen(i)}
                >
                  <span className="seq w-14 shrink-0">
                    {auto ? (i === 0 ? "direct" : i === 1 ? "check" : `vote ${i}`) : i + 1}
                  </span>
                  <span className={`truncate ${a.key === winner ? "text-accent" : "text-fg-2"}`}>
                    {a.key.length <= MAX_VOTABLE ? readable(a.answer) || "no short answer" : "no short answer"}
                  </span>
                </button>
              </li>
            ))}
          </ol>
        </div>
        <div className="min-w-0">
          <h4 className="field-label">Votes</h4>
          {ranked.length === 0 && <p className="text-sm text-fg-2">None. These replies are prose, so there is no answer to count.</p>}
          <ul className="space-y-2">
            {ranked.map(([key, row]) => (
              <li key={key} className="font-mono text-[13px]">
                <div className="flex justify-between gap-4">
                  <span className={`truncate ${key === winner ? "text-accent" : "text-fg-2"}`}>
                    {readable(row.answer)}
                  </span>
                  <span className="tabular-nums text-fg-2">{row.votes}</span>
                </div>
                <div className="mt-1 h-1.5 rounded-xs bg-white/5">
                  <div
                    className="bar h-full rounded-xs"
                    style={{
                      width: `${(100 * row.votes) / voters.length}%`,
                      background: key === winner ? "var(--accent)" : "var(--accent-2)",
                    }}
                  />
                </div>
              </li>
            ))}
          </ul>
          {auto && <p className="mt-4 font-mono text-xs text-fg-2">{verdict(run)}</p>}
          {!auto && ranked.length > 1 && ranked[0][1].votes === ranked[1][1].votes && (
            <p className="mt-4 text-sm text-fg-2">A tie goes to the answer that appeared first.</p>
          )}
        </div>
      </div>
      {attempt && (
        <div className="panel mt-6 p-4">
          <h4 className="field-label">{auto ? `Call ${used.indexOf(attempt) + 1}` : `Attempt ${attempt.id}`}, full reply</h4>
          <Clamp key={attempt.id} text={attempt.reasoning} />
        </div>
      )}
    </div>
  );
}

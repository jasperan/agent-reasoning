"use client";

import { useState } from "react";
import { Prose } from "./Prose";

/** Where to cut: at a space, and never inside a formula, bold text or code, or on a line with nothing but a marker. */
function cutAt(text: string, limit: number): number {
  const head = text.slice(0, limit);
  let end = Math.max(head.lastIndexOf("\n"), head.lastIndexOf(" "));
  for (const mark of ["$$", "$", "**", "`"]) {
    if (head.slice(0, end).split(mark).length % 2 === 0) end = head.slice(0, end).lastIndexOf(mark);
  }
  const line = head.slice(head.lastIndexOf("\n", end - 1) + 1, end);
  if (!/[a-z0-9]{2}/i.test(line)) end = head.lastIndexOf("\n", end - 1);
  return end > limit / 3 ? end : limit;
}

/** Long model output, cut with a button that opens the rest. */
export function Clamp({ text, limit = 420 }: { text: string; limit?: number }) {
  const [open, setOpen] = useState(false);
  const long = text.length > limit * 1.3;
  if (!long) return <Prose text={text} />;
  return (
    <>
      <Prose text={open ? text : `${text.slice(0, cutAt(text, limit)).trimEnd()} …`} />
      <button type="button" className="text-button" aria-expanded={open} onClick={() => setOpen(!open)}>
        {open ? "Show less" : `Show all ${text.length.toLocaleString("en")} characters`}
      </button>
    </>
  );
}

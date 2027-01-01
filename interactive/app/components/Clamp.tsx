"use client";

import { useState } from "react";
import { Prose } from "./Prose";

/** Long model output, cut with a button that opens the rest. */
export function Clamp({ text, limit = 420 }: { text: string; limit?: number }) {
  const [open, setOpen] = useState(false);
  const long = text.length > limit * 1.3;
  if (!long) return <Prose text={text} />;
  const cut = text.slice(0, limit);
  const end = Math.max(cut.lastIndexOf("\n"), cut.lastIndexOf(" "));
  return (
    <>
      <Prose text={open ? text : `${text.slice(0, end > 0 ? end : limit).trimEnd()} …`} />
      <button type="button" className="text-button" aria-expanded={open} onClick={() => setOpen(!open)}>
        {open ? "Show less" : `Show all ${text.length.toLocaleString("en")} characters`}
      </button>
    </>
  );
}

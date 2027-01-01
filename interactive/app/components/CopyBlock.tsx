"use client";

import { useEffect, useState } from "react";

/** A command or snippet with a copy button. `children` is a styled version of `code`. */
export function CopyBlock({
  code,
  title,
  children,
}: {
  code: string;
  title: string;
  children?: React.ReactNode;
}) {
  const [state, setState] = useState<"idle" | "copied" | "failed">("idle");

  useEffect(() => {
    if (state === "idle") return;
    const timer = setTimeout(() => setState("idle"), 1800);
    return () => clearTimeout(timer);
  }, [state]);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(code);
      setState("copied");
    } catch {
      setState("failed");
    }
  };

  return (
    <div className="copy-block">
      <div className="copy-head">
        <span>{title}</span>
        <button type="button" className="copy-button" onClick={copy} aria-label={`Copy: ${title}`}>
          <span aria-live="polite">
            {state === "copied" ? "Copied" : state === "failed" ? "Select it" : "Copy"}
          </span>
        </button>
      </div>
      <pre tabIndex={0} aria-label={title}>
        {children ?? code}
      </pre>
    </div>
  );
}

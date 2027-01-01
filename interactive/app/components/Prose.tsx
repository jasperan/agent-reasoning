import { Fragment, type ReactNode } from "react";

/** Turns the LaTeX that models like to write into plain characters. */
function plainMath(text: string): string {
  return text
    .replace(/\\begin\{[^}]*\}(\{[^}]*\})?|\\end\{[^}]*\}|\\hline/g, "")
    .replace(/\\d?frac\{([^{}]*)\}\{([^{}]*)\}/g, "$1/$2")
    .replace(/\\(?:text|mathbf|textbf|mathrm|boxed|phantom)\{([^{}]*)\}/g, "$1")
    .replace(/\^\{?\\circ\}?/g, "°")
    .replace(/\\times/g, "×")
    .replace(/\\div/g, "÷")
    .replace(/\\cdot/g, "·")
    .replace(/\\approx/g, "≈")
    .replace(/\\(?:rightarrow|to|implies)\b/g, "→")
    .replace(/\\(?:left|right|quad|,|;|!)/g, "")
    .replace(/\\\$/g, "$")
    .replace(/\{,\}/g, ",")
    .replace(/\\([%{}])/g, "$1")
    .replace(/\\theta/g, "θ")
    .replace(/\\\\/g, "\n")
    .replace(/\\([a-zA-Z]+)/g, "$1");
}

function cleanMath(text: string): string {
  return text
    .replace(/\$\$([\s\S]*?)\$\$/g, (_, m: string) => plainMath(m).trim())
    .replace(/\\\[([\s\S]*?)\\\]/g, (_, m: string) => plainMath(m).trim())
    .replace(/\\\(([\s\S]*?)\\\)/g, (_, m: string) => plainMath(m).trim())
    .replace(/(^|[^\\$])\$(?!\s)([^$\n]*?[^\s$\\])\$(?!\d)/g, (_, a: string, m: string) => a + plainMath(m));
}

function inline(text: string): ReactNode[] {
  return text.split(/(\*\*[^*\n]+\*\*|`[^`\n]+`|\*[^*\s][^*\n]*\*)/g).map((part, i) => {
    if (part.startsWith("**") && part.length > 4) return <strong key={i}>{part.slice(2, -2)}</strong>;
    if (part.startsWith("`") && part.length > 2) return <code key={i}>{part.slice(1, -1)}</code>;
    if (part.startsWith("*") && part.endsWith("*") && part.length > 2) return <em key={i}>{part.slice(1, -1)}</em>;
    return <Fragment key={i}>{part}</Fragment>;
  });
}

/** Model output with its Markdown shown as type. The words are never changed. */
export function Prose({ text }: { text: string }) {
  const blocks = text.split(/(```[\s\S]*?(?:```|$))/g);
  return (
    <div className="prose-model">
      {blocks.map((block, i) => {
        if (block.startsWith("```")) {
          return (
            <pre key={i} tabIndex={0}>
              {block.replace(/^```\w*\n?/, "").replace(/\n?```$/, "")}
            </pre>
          );
        }
        return cleanMath(block)
          .split("\n")
          .filter((line) => line.trim() && !/^\s*([-*_])\1{2,}\s*$/.test(line))
          .map((line, j) => {
            const indent = Math.min(3, Math.floor((line.match(/^\s*/)?.[0].length ?? 0) / 2));
            const bullet = line.match(/^\s*(?:[-*•]|(\d+)[.)])\s+(.*)$/);
            if (bullet) {
              return (
                <p key={`${i}-${j}`} className="item" style={{ marginLeft: indent * 14 }}>
                  <span aria-hidden={!bullet[1]}>{bullet[1] ? `${bullet[1]}.` : "·"}</span>
                  <span>{inline(bullet[2])}</span>
                </p>
              );
            }
            const heading = line.match(/^\s*#{1,6}\s+(.*)$/);
            return (
              <p key={`${i}-${j}`}>{heading ? <strong>{heading[1].replace(/\*\*/g, "")}</strong> : inline(line)}</p>
            );
          });
      })}
    </div>
  );
}

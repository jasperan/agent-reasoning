import hero from "@/data/hero.json";
import { Clamp } from "./Clamp";

const WHAT: Record<string, string> = {
  "": "Ollama as usual: the model thinks, then answers",
  "+cot": "Writes numbered steps, then the answer",
  "+auto": "Answers, checks itself once, and the two agree",
  "+consistency": "Answers five times; the most common answer wins",
};

const count = (n: number) => n.toLocaleString("en");

/** Five runs of the same request per name. Shows the one with the middle token total. */
const ROWS = Object.entries(WHAT).map(([suffix, what]) => {
  const runs = hero.runs.filter((r) => r.model === `qwen3.5:4b${suffix}`).sort((a, b) => a.tokens - b.tokens);
  return { suffix, what, run: runs[Math.floor(runs.length / 2)], low: runs[0].tokens, high: runs[runs.length - 1].tokens };
});
const MOST = Math.max(...ROWS.map((r) => r.high));

export function HeroDemo() {
  return (
    <figure className="hero-demo">
      <p className="border-b border-border px-5 py-4 text-[15px] leading-6">{hero.request.prompt}</p>
      {ROWS.map(({ suffix, what, run, low, high }) => (
        <details key={suffix} className="group border-b border-border">
          <summary className="block px-5 py-3 [&::-webkit-details-marker]:hidden">
            <span className="flex items-baseline justify-between gap-4 font-mono text-[15px] text-foreground">
              <span>
                qwen3.5:4b<span className="text-accent">{suffix}</span>
                <span className="ml-2 inline-block text-fg-2 transition-transform group-open:rotate-90" aria-hidden="true">›</span>
              </span>
              <span className="shrink-0 tabular-nums">
                {count(run.tokens)}
                <span className="max-sm:hidden"> tokens</span>
              </span>
            </span>
            <span className="mt-1 flex items-baseline justify-between gap-4 text-xs leading-5 text-fg-2">
              <span>{what}</span>
              <span className="shrink-0">{run.calls === 1 ? "1 call" : `${run.calls} calls`}</span>
            </span>
            <span className="relative mt-2 block h-1.5 rounded-xs bg-white/5" aria-hidden="true">
              <i
                className="absolute inset-y-0 left-0 rounded-xs"
                style={{ width: `${(100 * run.tokens) / MOST}%`, background: suffix ? "var(--accent)" : "var(--accent-2)" }}
              />
              <i
                className="absolute -inset-y-0.5 border-x border-foreground"
                style={{ left: `${(100 * low) / MOST}%`, width: `${(100 * (high - low)) / MOST}%` }}
              />
            </span>
          </summary>
          <div className="px-5 pb-4">
            <div className="max-h-64 overflow-y-auto" tabIndex={0} role="region" aria-label={`Steps of qwen3.5:4b${suffix}`}>
              <p className="field-label">Steps, in the thinking field</p>
              <Clamp text={run.thinking.trim()} limit={Infinity} />
              <p className="field-label mt-4">Answer, in the response field</p>
              <Clamp text={run.response} limit={Infinity} />
            </div>
          </div>
        </details>
      ))}
      <figcaption className="px-5 py-3 text-xs leading-5 text-fg-2">
        All 20 answers were 36. Each name ran five times: the number is the tokens of the middle run, prompt plus reply, and
        the marks show the range. The question is easy on purpose, so it shows what a name does and costs, not which one is{" "}
        <a className="link" href="#results">right more often</a>. Open a name to read its steps.
      </figcaption>
    </figure>
  );
}

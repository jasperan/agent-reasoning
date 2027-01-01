import direct from "@/data/runs/standard--mul-hard.json";
import voted from "@/data/runs/consistency--hero.json";
import { samples, type Run } from "@/explorer/run";

const plain = (text: string) => text.replace(/[*$`]/g, "");

/** The same question under two model names, from two recorded runs. */
export function HeroDemo() {
  const attempts = samples(voted as unknown as Run);
  const votes = attempts.filter((a) => a.key === attempts.find((b) => b.answer === voted.answer)?.key).length;
  return (
    <figure className="hero-demo">
      <p className="border-b border-border px-5 py-4 text-[15px] leading-6">{direct.question}</p>
      <div className="border-b border-border px-5 py-4 font-mono">
        <p className="text-[15px]">{direct.model}</p>
        <p className="mt-3 flex items-baseline justify-between gap-4">
          <span className="text-2xl tabular-nums text-fg-2">{direct.answer}</span>
          <span className="text-xs text-fg-2">wrong, 1 call, {direct.completion_tokens} tokens</span>
        </p>
      </div>
      <div className="px-5 py-4 font-mono">
        <p className="text-[15px]">
          {voted.model}
          <span className="text-accent">+consistency</span>
        </p>
        <ol className="mt-3 space-y-1 text-[13px] text-fg-2" aria-label="Five attempts">
          {attempts.map((a, i) => (
            <li key={a.id} className="attempt flex gap-3" style={{ animationDelay: `${300 + i * 260}ms` }}>
              <span>attempt {a.id}</span>
              <span className="tabular-nums">{plain(a.answer)}</span>
            </li>
          ))}
        </ol>
        <p className="attempt mt-3 flex items-baseline justify-between gap-4" style={{ animationDelay: "1700ms" }}>
          <span className="text-2xl tabular-nums text-accent">{plain(voted.answer)}</span>
          <span className="text-xs text-fg-2">
            right, {votes} of {attempts.length} votes, {voted.completion_tokens.toLocaleString("en")} tokens
          </span>
        </p>
      </div>
      <figcaption className="border-t border-border px-5 py-3 text-xs leading-5 text-fg-2">
        Two recorded runs, on a question picked because the direct answer misses it. Over{" "}
        <a className="link" href="#results">1,000 questions</a> the model got 83.0% right directly, 87.5% with
        +consistency, and 87.3% with its own thinking mode and no strategy.
      </figcaption>
    </figure>
  );
}

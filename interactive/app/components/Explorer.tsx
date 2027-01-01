"use client";

import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { loadRun } from "@/explorer/load";
import type { Routing, Run } from "@/explorer/run";
import { STRATEGIES } from "@/explorer/strategies";
import { RoutingView } from "./RoutingView";
import { RunView } from "./RunView";

// Section ids of the previous site, so that old links still open the right strategy.
const OLD_IDS: Record<string, string> = { ltm: "least_to_most" };

function subscribe(onChange: () => void) {
  window.addEventListener("hashchange", onChange);
  return () => window.removeEventListener("hashchange", onChange);
}

/** The strategy named in the address, or null when the hash points elsewhere on the page. */
function useStrategyFromHash() {
  const hash = useSyncExternalStore(subscribe, () => window.location.hash.slice(1), () => "");
  const id = OLD_IDS[hash] ?? hash;
  return STRATEGIES.some((s) => s.id === id) ? id : null;
}

export function Explorer() {
  const fromHash = useStrategyFromHash();
  const [kept, setKept] = useState(STRATEGIES[0].id);
  if (fromHash && fromHash !== kept) setKept(fromHash);
  const strategy = STRATEGIES.find((s) => s.id === kept)!;
  const panel = useRef<HTMLDivElement>(null);

  // The hash is a strategy id, not an element id, so the page scrolls to the panel itself.
  useEffect(() => {
    if (fromHash) panel.current?.scrollIntoView({ block: "start" });
  }, [fromHash]);

  return (
    <div className="grid gap-8 lg:grid-cols-[232px_minmax(0,1fr)]">
      <nav aria-label="Strategies" className="hidden lg:block">
        <ul className="sticky top-20 border-l border-border">
          {STRATEGIES.map((s) => (
            <li key={s.id}>
              <a href={`#${s.id}`} className="strategy-link" aria-current={s.id === strategy.id ? "true" : undefined}>
                {s.name}
              </a>
            </li>
          ))}
        </ul>
      </nav>
      <label className="block lg:hidden">
        <span className="field-label">Strategy</span>
        <select
          className="select"
          value={strategy.id}
          onChange={(e) => {
            window.location.hash = e.target.value;
          }}
        >
          {STRATEGIES.map((s) => (
            <option key={s.id} value={s.id}>
              {s.name}
            </option>
          ))}
        </select>
      </label>
      <div ref={panel} className="min-w-0 scroll-mt-20">
        <StrategyPanel key={strategy.id} id={strategy.id} />
      </div>
    </div>
  );
}

function StrategyPanel({ id }: { id: string }) {
  const strategy = STRATEGIES.find((s) => s.id === id)!;
  const [slug, setSlug] = useState(strategy.runs[0].slug);
  const [loaded, setLoaded] = useState<{ slug: string; run: Run | Routing } | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let current = true;
    loadRun(id, slug).then(
      (run) => current && setLoaded({ slug, run }),
      () => current && setFailed(true),
    );
    return () => {
      current = false;
    };
  }, [id, slug]);

  const ready = loaded?.slug === slug ? loaded.run : null;
  const note = strategy.runs.find((r) => r.slug === slug)?.note;
  const suffix = id === "standard" ? "" : `+${id}`;

  return (
    <article aria-label={strategy.name}>
      <p className="mb-2 overflow-x-auto font-mono text-sm text-fg-2">
        qwen3.5:4b<span className="text-accent">{suffix}</span>
      </p>
      <h3 className="text-2xl font-medium tracking-tight">{strategy.name}</h3>
      <p className="mt-3 max-w-2xl leading-7 text-fg-2">{strategy.what}</p>
      <dl className="my-6 grid gap-x-8 gap-y-4 border-y border-border py-5 sm:grid-cols-3">
        <div>
          <dt className="field-label">Worth a try when</dt>
          <dd className="text-sm leading-6">{strategy.use}</dd>
        </div>
        <div>
          <dt className="field-label">Limits</dt>
          <dd className="text-sm leading-6">{strategy.limit}</dd>
        </div>
        <div>
          <dt className="field-label">Model calls</dt>
          <dd className="text-sm leading-6">
            {strategy.calls}
            {strategy.paper && (
              <>
                {". "}
                <a className="link" href={strategy.paper.url}>
                  {strategy.paper.label}
                </a>
              </>
            )}
          </dd>
        </div>
      </dl>
      <div className="widget-shell">
        <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap gap-2" role="group" aria-label="Recorded runs">
            {strategy.runs.length > 1 && strategy.runs.map((r) => (
              <button
                key={r.slug}
                type="button"
                className="btn-mono"
                aria-pressed={r.slug === slug}
                onClick={() => {
                  setFailed(false);
                  setSlug(r.slug);
                }}
              >
                {r.label}
              </button>
            ))}
          </div>
          <span className="font-mono text-xs text-fg-2">
            {ready && `Recorded with ${ready.version}${ready.commit ? ` + fixes, ${ready.commit}` : ""}`}
          </span>
        </div>
        {note && <p className="mb-6 border-l-2 border-accent pl-3 text-sm leading-6">{note}</p>}
        {ready ? (
          "table" in ready ? (
            <RoutingView routing={ready} />
          ) : (
            <RunView key={slug} run={ready} />
          )
        ) : (
          <p className="min-h-72 text-sm text-fg-2" role="status">
            {failed ? "This recording could not be loaded. Reload the page to try again." : "Loading the recording"}
          </p>
        )}
      </div>
    </article>
  );
}

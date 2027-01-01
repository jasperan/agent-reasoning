"use client";

import { useMemo, useState } from "react";
import { treeNodes, type Run, type TreeNode } from "@/explorer/run";
import { Clamp } from "./Clamp";

const MAX_CHILDREN = 2; // MCTSAgent.max_children
const ROW = 62;

interface Stats {
  visits: number;
  wins: number;
}

/** Visits and summed scores after each new node, as MCTSAgent._backpropagate counts them. */
function backpropagate(nodes: TreeNode[]): Map<string, Stats> {
  const stats = new Map(nodes.map((n) => [n.id, { visits: 0, wins: 0 }]));
  const parent = new Map(nodes.map((n) => [n.id, n.parent]));
  for (const node of nodes) {
    if (node.score === null) continue;
    for (let id: string | null = node.id; id !== null; id = parent.get(id) ?? null) {
      const entry = stats.get(id)!;
      entry.visits += 1;
      entry.wins += node.score;
    }
  }
  return stats;
}

const rate = (s: Stats) => (s.visits > 0 ? s.wins / s.visits : 0);

function childrenOf(nodes: TreeNode[]): Map<string, TreeNode[]> {
  const map = new Map<string, TreeNode[]>();
  for (const n of nodes) {
    if (n.parent !== null) map.set(n.parent, [...(map.get(n.parent) ?? []), n]);
  }
  return map;
}

/** MCTSAgent._select: walk down by UCB1 until a node has room for another child. */
function select(nodes: TreeNode[], stats: Map<string, Stats>, c: number): string {
  const kids = childrenOf(nodes);
  let id = nodes[0].id;
  for (;;) {
    const children = kids.get(id) ?? [];
    if (children.length < MAX_CHILDREN) return id;
    const parentVisits = stats.get(id)!.visits;
    let best = -1;
    for (const child of children) {
      const s = stats.get(child.id)!;
      const ucb = rate(s) + c * Math.sqrt(Math.log(parentVisits) / s.visits);
      if (ucb > best) {
        best = ucb;
        id = child.id;
      }
    }
  }
}

/** Ids from the root to the node that writes the answer. */
function winningPath(nodes: TreeNode[], run: Run, stats: Map<string, Stats>): string[] {
  const kids = childrenOf(nodes);
  if (run.strategy === "mcts") {
    const path = [nodes[0].id];
    for (let next = kids.get(path[0]); next?.length; next = kids.get(path[path.length - 1])) {
      path.push(next.reduce((a, b) => (rate(stats.get(b.id)!) > rate(stats.get(a.id)!) ? b : a)).id);
    }
    return path;
  }
  const deepest = Math.max(...nodes.map((n) => n.depth));
  const last = nodes.filter((n) => n.depth === deepest);
  const best = last.reduce((a, b) => ((b.score ?? 0) > (a.score ?? 0) ? b : a));
  const byId = new Map(nodes.map((n) => [n.id, n]));
  const path: string[] = [];
  for (let n: TreeNode | undefined = best; n; n = n.parent ? byId.get(n.parent) : undefined) path.unshift(n.id);
  return path;
}

/** Leaves side by side, every parent centred over its children. */
function layout(nodes: TreeNode[]) {
  const kids = childrenOf(nodes);
  const x = new Map<string, number>();
  let leaf = 0;
  const place = (id: string): number => {
    const children = kids.get(id) ?? [];
    const at =
      children.length === 0
        ? leaf++
        : children.map((c) => place(c.id)).reduce((a, b) => a + b, 0) / children.length;
    x.set(id, at);
    return at;
  };
  place(nodes[0].id);
  return { x, leaves: Math.max(1, leaf) };
}

export function Tree({ run }: { run: Run }) {
  const all = useMemo(() => treeNodes(run), [run]);
  const mcts = run.strategy === "mcts";
  const [shown, setShown] = useState(all.length);
  const [c, setC] = useState(1.414);
  const nodes = all.slice(0, shown);
  const stats = backpropagate(nodes);
  const path = winningPath(nodes, run, stats);
  const [picked, setPicked] = useState<string | null>(null);
  const current = nodes.find((n) => n.id === picked) ?? nodes.find((n) => n.id === path[path.length - 1])!;
  // Laid out from the full tree, so that nodes stay put while it grows.
  const { x, leaves } = useMemo(() => layout(all), [all]);
  const depth = Math.max(...all.map((n) => n.depth));
  const at = (id: string) => `${((x.get(id)! + 0.5) / leaves) * 100}%`;
  const py = (n: TreeNode) => 24 + n.depth * ROW;
  const next = mcts && shown <= all.length ? select(nodes, stats, c) : null;
  const score = (n: TreeNode) => (mcts ? rate(stats.get(n.id)!) : n.score);
  const name = (n: TreeNode) => (n.parent === null ? "Q" : n.id);

  return (
    <div>
      {mcts && (
        <div className="mb-6 grid gap-x-10 gap-y-3 sm:grid-cols-2">
          <label className="block">
            <span className="field-label flex justify-between">
              Round <output className="text-foreground">{shown - 1} of {all.length - 1}</output>
            </span>
            <input type="range" min={2} max={all.length} value={shown} onChange={(e) => setShown(Number(e.target.value))} />
          </label>
          <label className="block">
            <span className="field-label flex justify-between">
              Exploration constant <output className="text-foreground">{c.toFixed(2)}</output>
            </span>
            <input type="range" min={0.1} max={3} step={0.1} value={c} onChange={(e) => setC(Number(e.target.value))} />
          </label>
        </div>
      )}
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_300px]">
        <div className="overflow-x-auto" tabIndex={0} role="group" aria-label="Reasoning tree. Choose a node to read its step.">
          <div className="relative" style={{ width: `max(${leaves * 52}px, min(100%, ${leaves * 88}px))`, height: 48 + depth * ROW }}>
            <svg className="absolute inset-0" width="100%" height={48 + depth * ROW} aria-hidden="true">
              {nodes.map((n) => {
                const parent = nodes.find((p) => p.id === n.parent);
                if (!parent) return null;
                const on = path.includes(n.id) && path.includes(parent.id);
                return (
                  <line
                    key={n.id}
                    x1={at(parent.id)}
                    y1={py(parent) + 14}
                    x2={at(n.id)}
                    y2={py(n) - 14}
                    stroke={on ? "var(--accent)" : "var(--line-strong)"}
                    strokeWidth={on ? 1.5 : 1}
                    strokeDasharray={n.pruned ? "3 4" : undefined}
                  />
                );
              })}
            </svg>
            {nodes.map((n) => {
              const value = score(n);
              const on = path.includes(n.id);
              return (
                <button
                  key={n.id}
                  type="button"
                  onClick={() => setPicked(n.id)}
                  aria-pressed={current.id === n.id}
                  aria-label={
                    n.parent === null
                      ? "The question"
                      : `Step ${n.id}, score ${(value ?? 0).toFixed(2)}${n.pruned ? ", dropped" : ""}${on ? ", on the chosen path" : ""}`
                  }
                  className={`tree-node ${on ? "on" : ""} ${n.pruned ? "pruned" : ""} ${next === n.id ? "next" : ""}`}
                  style={{ left: at(n.id), top: py(n) }}
                >
                  {n.parent === null ? name(n) : (value ?? 0).toFixed(2)}
                </button>
              );
            })}
          </div>
        </div>
        <div className="panel min-w-0 p-4" aria-live="polite">
          <h4 className="field-label">
            {current.parent === null
              ? "The question"
              : `Step ${current.id}, depth ${current.depth}${current.pruned ? ", dropped" : ""}`}
          </h4>
          <Clamp key={current.id} text={current.text} limit={300} />
          {mcts && (
            <p className="mt-3 font-mono text-xs text-fg-2">
              {stats.get(current.id)!.visits} {stats.get(current.id)!.visits === 1 ? "visit" : "visits"}, mean score {rate(stats.get(current.id)!).toFixed(2)}
            </p>
          )}
        </div>
      </div>
      <p className="mt-4 text-sm text-fg-2">
        {mcts
          ? "Numbers are mean scores. Amber is the path with the best mean at every level. The dashed ring marks where UCB1 would add the next step; the recorded run used 1.414, so moving the constant changes only the ring."
          : "Numbers are the model's own scores for each path. Dashed branches were dropped. Amber is the path that wrote the answer."}
      </p>
    </div>
  );
}

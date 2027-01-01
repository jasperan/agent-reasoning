import type { Routing, Run } from "./run";

/** Each recording is its own chunk, fetched when it is first opened. */
export async function loadRun(strategy: string, slug: string): Promise<Run | Routing> {
  const file = await import(`@/data/runs/${strategy}--${slug}.json`);
  return file.default;
}

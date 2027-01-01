import { existsSync } from "node:fs";
import { join } from "node:path";

export const BASE = process.env.NODE_ENV === "production" ? "/agent-reasoning" : "";

/** Public URL of the first file that exists in public/media, or null. Read at build time. */
export function media(...names: string[]): string | null {
  const found = names.find((name) => existsSync(join(process.cwd(), "public/media", name)));
  return found ? `${BASE}/media/${found}` : null;
}

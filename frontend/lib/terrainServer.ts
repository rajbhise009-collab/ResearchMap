import fs from "fs";
import path from "path";
import type { TerrainData } from "./terrain";
import { getRecords } from "./records";

/** The terrain for one library, or null when it has not been built (a new library is drawn on the next weekly run). */
export function getTerrain(slug: string): TerrainData | null {
  const f = path.join(process.cwd(), "public", "data", "terrain", `${slug}.json`);
  if (!fs.existsSync(f)) return null;
  const t = JSON.parse(fs.readFileSync(f, "utf8")) as TerrainData;
  const title = new Map(getRecords().filter((r) => r.library === slug).map((r) => [r.qid, r.title]));
  return { ...t, marks: t.marks.map((m) => (m.kind === "disagreement" ? { ...m, title: title.get(m.id) ?? m.title } : m)) };
}

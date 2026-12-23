import fs from "fs";
import path from "path";
import type { TerrainData } from "./terrain";
import { getRecords } from "./records";
import { isLessSure } from "./pairTitle";

/** The terrain for one library, or null when it has not been built (a new library is drawn on the next weekly run). */
export function getTerrain(slug: string): TerrainData | null {
  const f = path.join(process.cwd(), "public", "data", "terrain", `${slug}.json`);
  if (!fs.existsSync(f)) return null;
  const t = JSON.parse(fs.readFileSync(f, "utf8")) as TerrainData;
  const rec = new Map(getRecords().filter((r) => r.library === slug).map((r) => [r.qid, r]));
  return { ...t, marks: t.marks.map((m) => (m.kind === "disagreement" ? { ...m, title: rec.get(m.id)?.title ?? m.title,
    status: isLessSure(rec.get(m.id)?.verdict, rec.get(m.id)?.title) ? "less-sure" as const : m.status } : m)) };
}

import fs from "fs";
import path from "path";
import type { TerrainData } from "./terrain";

/** The terrain for one library, or null when it has not been built (a new library is drawn on the next weekly run). */
export function getTerrain(slug: string): TerrainData | null {
  const f = path.join(process.cwd(), "public", "data", "terrain", `${slug}.json`);
  return fs.existsSync(f) ? (JSON.parse(fs.readFileSync(f, "utf8")) as TerrainData) : null;
}

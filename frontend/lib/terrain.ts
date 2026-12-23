// Terrain maps (tools/terrain/build_terrain.py -> public/data/terrain/<slug>.json), at build time.
// Types are shared with the client (the home page swaps terrains), the reader is server-only.
export interface TerrainMark {
  id: string; kind: "open" | "disagreement" | "limit" | "bridge";
  status: "open" | "real" | "set-aside" | "unchecked" | "limit"; href: string; title: string; title_full?: string; pts: number[][];
}
export interface TerrainData {
  slug: string; W: number; H: number; n: number; bbox: number[]; caption: string;
  papers: Array<[string, number, number]>;
  contours: Array<{ level: number; d: string }>;
  regions: Array<{ x: number; y: number; label: string }>;
  marks: TerrainMark[];
}

/** The map without flagged pairs that are set aside or not checked yet: small maps have no switch for them (a library's own map has). */
export const resultsOnly = (t: TerrainData): TerrainData => ({ ...t, marks: t.marks.filter((m) => m.status !== "unchecked" && m.status !== "set-aside") });

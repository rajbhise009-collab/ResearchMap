// The evidence explorer's coverage map, computed at build time from the published library files only. Counting, never
// judging: each cell is a count of records or papers, and an empty cell means "none in this corpus".
import { getLibraries, getSiteFacts, readFromLibrary, siteTotals } from "./data";
import { libraryTiles } from "./survey";
import { getRecords } from "./records";

import type { CovPaper, CovLibrary, Coverage } from "./coverageTypes";
export type { CovPaper, CovLibrary, Coverage };

interface PaperRow { wid: string; title: string; year: number | null }
interface PaperFile { limitations?: Array<{ normalized_category?: string | null }> }

export function getCoverage(topCategories = 8): Coverage {
  const facts = getSiteFacts().libraries;
  const tiles = libraryTiles();
  const libs: CovLibrary[] = getLibraries().libraries.map((l) => {
    const f = facts.find((x) => x.slug === l.slug);
    const t = tiles.find((x) => x.slug === l.slug);
    const limits: Record<string, CovPaper[]> = {};
    let rows: PaperRow[] = [];
    try { rows = readFromLibrary<{ items: PaperRow[] }>(l, "papers.json").items; } catch { rows = []; }
    for (const p of rows) {
      let d: PaperFile | null = null;
      try { d = readFromLibrary<PaperFile>(l, `paper/${p.wid}.json`); } catch { d = null; }
      const cats = new Set((d?.limitations ?? []).map((x) => (x.normalized_category || "").trim()).filter(Boolean));
      for (const c of cats) (limits[c] ??= []).push({ wid: p.wid, title: p.title, year: p.year });
    }
    return { slug: l.slug, name: l.name, papers: f?.papers ?? l.n_papers, fullText: f?.full_text ?? 0, abstractOnly: f?.abstract_only ?? 0,
      kinds: { open: t?.open ?? 0, real: t?.real ?? 0, limit: t?.limits ?? 0, method: t?.methods ?? 0 },
      flagged: getRecords().filter((r) => r.library === l.slug && r.kind === "disagreement" && r.status === "listed" && (!r.verdict || r.verdict === "unaudited")).length,
      limits };
  });
  // the categories reported by the most papers across all libraries, by count (ties by name)
  const n = new Map<string, number>();
  libs.forEach((l) => Object.entries(l.limits).forEach(([c, ps]) => n.set(c, (n.get(c) ?? 0) + ps.length)));
  const categories = [...n.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, topCategories).map(([c]) => c);
  // keep only what the page shows, so the page stays small
  for (const l of libs) l.limits = Object.fromEntries(categories.filter((c) => l.limits[c]).map((c) => [c, l.limits[c]]));
  const site = siteTotals();
  return { libraries: libs, categories,
    totals: { papers: site.papers, shared: site.shared, fullText: libs.reduce((s, l) => s + l.fullText, 0) } };
}
export { catLabel } from "./coverageTypes";

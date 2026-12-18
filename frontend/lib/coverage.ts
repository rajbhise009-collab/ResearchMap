// The evidence explorer's coverage map, computed at build time from the published library files only. Counting, never
// judging: each cell is a count of records or papers, and an empty cell means "none in this corpus".
import { getLibraries, getSiteFacts, readFromLibrary } from "./data";
import { libraryTiles } from "./survey";

export interface CovPaper { wid: string; title: string; year: number | null }
export interface CovLibrary {
  slug: string; name: string; papers: number; fullText: number; abstractOnly: number;
  kinds: { open: number; real: number; limit: number; method: number };
  limits: Record<string, CovPaper[]>;     // limitation category -> the papers that report it
}
export interface Coverage { libraries: CovLibrary[]; categories: string[]; totals: { papers: number; fullText: number } }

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
      kinds: { open: t?.open ?? 0, real: t?.real ?? 0, limit: t?.limits ?? 0, method: t?.methods ?? 0 }, limits };
  });
  // the categories reported by the most papers across all libraries, by count (ties by name)
  const n = new Map<string, number>();
  libs.forEach((l) => Object.entries(l.limits).forEach(([c, ps]) => n.set(c, (n.get(c) ?? 0) + ps.length)));
  const categories = [...n.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, topCategories).map(([c]) => c);
  // keep only what the page shows, so the page stays small
  for (const l of libs) l.limits = Object.fromEntries(categories.filter((c) => l.limits[c]).map((c) => [c, l.limits[c]]));
  return { libraries: libs, categories,
    totals: { papers: libs.reduce((s, l) => s + l.papers, 0), fullText: libs.reduce((s, l) => s + l.fullText, 0) } };
}

/** "small-sample-size" -> "Small sample size" */
export const catLabel = (c: string) => { const s = c.replace(/[-_]+/g, " ").trim(); return s.charAt(0).toUpperCase() + s.slice(1); };

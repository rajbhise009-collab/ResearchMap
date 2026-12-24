// The paper lists of the libraries, put together. Shared by the build (the first rows of /papers/) and the browser (the
// rest, once it is asked for), so both draw the same rows in the same order. No React, no fetching.
import type { PaperSummary } from "./types";

/** A paper once, with every library it is in; the first one is where its page is opened from. */
export type PaperRow = Omit<PaperSummary, "excerpt"> & { libs: string[] };
export type PaperSource = "all" | "full" | "abstract";
export type PaperSort = "listed" | "title" | "year-new" | "year-old" | "full-first";
export const FIRST_ROWS = 60;

/** A paper in two libraries is one row. If one of them read its full text, that is the copy shown (lib/data siteTotals
 *  counts it the same way). */
export function mergePapers(lists: Array<{ slug: string; items: PaperSummary[] }>): PaperRow[] {
  const by = new Map<string, PaperRow>();
  for (const { slug, items } of lists) for (const { excerpt: _e, ...p } of items) {
    const had = by.get(p.wid);
    if (!had) by.set(p.wid, { ...p, libs: [slug] });
    else if (had.abstract_only && !p.abstract_only) by.set(p.wid, { ...p, libs: [slug, ...had.libs] });
    else had.libs.push(slug);
  }
  return [...by.values()];
}

// plain character order, not the system's language rules: the build machine and every browser must agree
const byTitle = (a: PaperRow, b: PaperRow) => {
  const x = (a.title ?? "").toLowerCase(), y = (b.title ?? "").toLowerCase();
  return x < y ? -1 : x > y ? 1 : a.wid < b.wid ? -1 : a.wid > b.wid ? 1 : 0;
};
export const newestFirst = (a: PaperRow, b: PaperRow) => (b.year ?? 0) - (a.year ?? 0) || byTitle(a, b);

/** Filter, then order. "listed" is the library's own order; with every library together it is newest first. */
export function pickPapers(rows: PaperRow[], { source, sort, find, all }: {
  source: PaperSource; sort: PaperSort; find: string; all: boolean;
}): PaperRow[] {
  const f = find.trim().toLowerCase();
  const out = rows.filter((p) => (source === "all" || (source === "full" ? !p.abstract_only : p.abstract_only))
    && (!f || (p.title ?? "").toLowerCase().includes(f)));
  if (sort === "title") out.sort(byTitle);
  else if (sort === "year-new" || (sort === "listed" && all)) out.sort(newestFirst);
  else if (sort === "year-old") out.sort((a, b) => (a.year ?? 9999) - (b.year ?? 9999) || byTitle(a, b));
  else if (sort === "full-first") out.sort((a, b) => Number(a.abstract_only) - Number(b.abstract_only) || (all ? newestFirst(a, b) : 0));
  return out;
}

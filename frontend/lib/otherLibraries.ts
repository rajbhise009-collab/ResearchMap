// "This looks like it's about <library>": checks a query against every
// other library's search index, in parallel, and returns the library whose
// index matches it most strongly (in_domain only). Indexes are fetched once
// per page load. Scales to any number of libraries.
import { ensureSlices } from "./slices";
import { asset } from "./basePath";
import { search } from "./search";

export interface OtherLib { slug: string; name: string; snapshot_path: string; blurb?: string }

const cache = new Map<string, Promise<any | null>>();

export function loadIndex(path: string): Promise<any | null> {
  let p = cache.get(path);
  if (!p) {
    p = fetch(asset(`${path}/search-index.json`))
      .then((r) => (r.ok ? r.json() : null))
      .catch(() => null)
      .then((j) => { if (!j) cache.delete(path); return j; });   // a failed load can be tried again
    cache.set(path, p);
  }
  return p;
}

/** Libraries whose index says in_domain for `query`, strongest first. */
export async function matchingLibraries(others: OtherLib[], query: string): Promise<OtherLib[]> {
  const scored = await Promise.all(others.map(async (o) => {
    const idx = await loadIndex(o.snapshot_path);
    if (!idx) return null;
    await ensureSlices(idx, () => search(idx, query, 1)).catch(() => undefined);
    const r = search(idx, query, 1);
    return r.verdict === "in_domain" ? { o, s: r.best + r.coverage } : null;
  }));
  return scored.filter((x): x is { o: OtherLib; s: number } => x !== null)
    .sort((a, b) => b.s - a.s || a.o.slug.localeCompare(b.o.slug))
    .map((x) => x.o);
}

/** How many results (gaps, not papers) each other library holds for `query`, for the scope line under search results.
 *  Only libraries whose index says in_domain are counted; the order is most results first. All in this browser. */
export async function otherLibraryCounts(others: OtherLib[], query: string): Promise<Array<{ lib: OtherLib; n: number }>> {
  const rows = await Promise.all(others.map(async (o) => {
    const idx = await loadIndex(o.snapshot_path);
    if (!idx) return null;
    await ensureSlices(idx, () => search(idx, query, 500)).catch(() => undefined);
    const r = search(idx, query, 500);
    if (r.verdict !== "in_domain") return null;
    const n = r.hits.filter((h) => h.type === "opportunity").length;
    return n ? { lib: o, n } : null;
  }));
  return rows.filter((x): x is { lib: OtherLib; n: number } => x !== null)
    .sort((a, b) => b.n - a.n || a.lib.name.localeCompare(b.lib.name));
}

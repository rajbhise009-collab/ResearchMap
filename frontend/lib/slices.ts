// Sliced search indexes (backend/app/api/search_index.py write_index). A large library's search-index.json is a
// manifest: the whole vocabulary (prefix matching and spelling need it) and every doc without its term weights.
// The weights live in search-index/<k>.json slices keyed by fnv1a(term) % n. Before a search, the terms the search
// will read are discovered by running it once against recording proxies, the slices holding them are fetched, and
// the unchanged search() then runs on real data (repeated until nothing new is needed). Search stays in the browser;
// a small library (no `slices` field) takes the same synchronous path as before.
import type { SearchIndex } from "./types";
import { asset } from "./basePath";

type Sliced = SearchIndex & { slices?: { n: number; dir: string }; __loaded?: Set<number>; __loading?: Map<number, Promise<void>> };

/** 32-bit FNV-1a over UTF-8; the twin of search_index.fnv1a. */
export function fnv1a(s: string): number {
  let h = 0x811c9dc5;
  for (const b of new TextEncoder().encode(s)) {
    h ^= b;
    h = Math.imul(h, 0x01000193) >>> 0;
  }
  return h >>> 0;
}

export function isSliced(index: SearchIndex): boolean {
  return !!(index as Sliced).slices;
}

function touchedTerms(index: SearchIndex, run: () => unknown): Set<string> {
  const seen = new Set<string>();
  const saved = index.docs.map((d) => d.terms);
  index.docs.forEach((d, i) => {
    d.terms = new Proxy(saved[i], {
      get(t, k) { if (typeof k === "string") seen.add(k); return Reflect.get(t, k); },
    }) as typeof d.terms;
  });
  try { run(); } finally { index.docs.forEach((d, i) => { d.terms = saved[i]; }); }
  return seen;
}

/** Load one slice into the index, once, however many callers ask. A failed load can be tried again. */
function loadSlice(ix: Sliced, k: number): Promise<void> {
  const loaded = (ix.__loaded ??= new Set<number>()), loading = (ix.__loading ??= new Map<number, Promise<void>>());
  if (loaded.has(k)) return Promise.resolve();
  const running = loading.get(k);
  if (running) return running;
  const p = (async () => {
    const r = await fetch(asset(`${ix.slices!.dir}/${k}.json`));
    if (!r.ok) throw new Error(`search slice ${k}: ${r.status}`);
    const shard = (await r.json()) as Record<string, Array<[number, number]>>;
    for (const [t, posts] of Object.entries(shard)) for (const [i, w] of posts) ix.docs[i].terms[t] = w;
    loaded.add(k);
  })().finally(() => loading.delete(k));
  loading.set(k, p);
  return p;
}

/** Once the page is ready, load the slices no search has asked for yet, one at a time, so search keeps answering if the
 *  connection drops. Not on a data-saver or 2G connection. */
export function preloadSlices(index: SearchIndex): void {
  const ix = index as Sliced;
  if (!ix.slices) return;
  const net = (navigator as Navigator & { connection?: { saveData?: boolean; effectiveType?: string } }).connection;
  if (net?.saveData || /2g/.test(net?.effectiveType ?? "")) return;
  const go = async () => {
    try { for (let k = 0; k < ix.slices!.n; k++) await loadSlice(ix, k); } catch { /* the next search asks again */ }
  };
  if ("requestIdleCallback" in window) window.requestIdleCallback(go, { timeout: 2000 }); else setTimeout(go, 500);
}

/** Load every slice of an index, whatever is being looked for. No-op for an unsliced index. */
export async function ensureAllSlices(index: SearchIndex): Promise<void> {
  const ix = index as Sliced;
  if (ix.slices) await Promise.all(Array.from({ length: ix.slices.n }, (_, k) => loadSlice(ix, k)));
}

/** Load every slice `run` (a search over `index`) needs. No-op for an unsliced index. */
export async function ensureSlices(index: SearchIndex, run: () => unknown): Promise<void> {
  const ix = index as Sliced;
  const s = ix.slices;
  if (!s) return;
  const loaded = (ix.__loaded ??= new Set<number>());
  for (let round = 0; round < 6; round++) {
    const need = new Set<number>();
    for (const t of touchedTerms(index, run)) {
      const k = fnv1a(t) % s.n;
      if (!loaded.has(k)) need.add(k);
    }
    if (!need.size) return;
    await Promise.all([...need].map((k) => loadSlice(ix, k)));
  }
}

/** Run `run` and hand its result to `apply`: at once for an unsliced index (unchanged behaviour), after the needed
 *  slices load for a sliced one. Returns a cancel function for effect cleanups (a late result is dropped). */
export function withSlices<T>(index: SearchIndex, run: () => T, apply: (r: T) => void): () => void {
  if (!isSliced(index)) { apply(run()); return () => {}; }
  let live = true;
  ensureSlices(index, run).catch(() => undefined).then(() => { if (live) apply(run()); });
  return () => { live = false; };
}

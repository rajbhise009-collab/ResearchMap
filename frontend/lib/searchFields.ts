// One search over every library at once ("all fields", the default). No merged index and no merged gate: each library's
// own index answers with its own honesty check (lib/search.ts), and only the libraries that pass it are shown. All of it
// runs in this browser; the words are never sent.
import type { GapDoc, LibraryManifest, PaperDoc, SearchIndex, SearchResult } from "./types";
import { loadIndex } from "./otherLibraries";
import { search, stem, tokenizePairs, SPECIFIC_MIN_DOCS } from "./search";
import { ensureSlices } from "./slices";
import { correctQuery, forgivingSearch, type Correction } from "./spell";
import { asset } from "./basePath";

export type FieldLib = Pick<LibraryManifest, "slug" | "name" | "snapshot_path" | "not_advice_note"> & { health_adjacent?: boolean };
export interface FieldGroup { lib: FieldLib; result: SearchResult; corrected: Correction | null }
export interface FieldResult { verdict: SearchResult["verdict"]; groups: FieldGroup[]; searched: number; failed: number }
type Opts = Parameters<typeof search>[3];

/** Can this library pass its own check at all? The share of the query it understands comes from its word list alone, so
 *  a library that cannot pass is ruled out before any of its slices are fetched. Exact: never drops a library that the
 *  full search would have shown. */
export function couldMatch(index: SearchIndex, query: string, opts: Opts = {}): boolean {
  const g = (index as SearchIndex & { gate?: Record<string, number> }).gate ?? {};
  const least = Math.min(Number(g.in_domain_coverage ?? 0), Number(g.rescue_coverage ?? 0));
  const passes = (q?: string) => {
    if (!q) return false;
    const r = search(index, q, 1, opts);
    return r.verdict === "typing" || r.verdict === "empty" || r.coverage >= least;
  };
  return passes(query) || passes(correctQuery(index, query, true)?.to) || passes(correctQuery(index, query)?.to);
}

/** The extra check for a search over every library. Asking eleven gates at once gives an off-topic pair of words eleven
 *  chances to pass: "black holes" passed ten of them, because "black" and "holes" are each somewhere in most libraries,
 *  never together. So with two or more ideas, a library counts only if its papers or questions hold two of them together:
 *  in SPECIFIC_MIN_DOCS places, or as a phrase of its own word list; in two places it is at the edge; below that, out.
 *  It can only make a verdict weaker, never stronger. While the last word may be half typed, it counts as any word that
 *  starts like it. */
export function togetherVerdict(index: SearchIndex, query: string, r: SearchResult): SearchResult["verdict"] {
  if ((r.verdict !== "in_domain" && r.verdict !== "borderline")) return r.verdict;
  const pairs = tokenizePairs(query, new Set(index.stopwords), index.synonyms);
  const half = r.typing ? pairs[pairs.length - 1]?.[0] : undefined;
  if (r.known.some((t, i) => i > 0 && `${r.known[i - 1]}__${t}` in index.idf)) return r.verdict;
  const words = new Map(pairs);
  const ideas = [...new Set(r.known)].filter((t) => t !== half).map((t) => [t, ...(index.synonyms[words.get(t) ?? ""] || []).map((s) => stem(s))]);
  if (half) ideas.push(r.expanded.filter((t) => t.startsWith(half)));
  if (ideas.length < 2) return r.verdict;
  let n = 0;
  for (const d of index.docs) if (ideas.filter((terms) => terms.some((t) => d.terms[t] !== undefined)).length >= 2) n += 1;
  return n >= SPECIFIC_MIN_DOCS ? r.verdict : n >= 2 ? "borderline" : "out_of_domain";
}

const nextTask = () => new Promise<void>((go) => setTimeout(go, 0));
const strength = (g: FieldGroup) => g.result.best + g.result.coverage;
const results = (g: FieldGroup) => g.result.hits.filter((h) => h.type === "opportunity").length;

/** Which libraries to show: the ones that pass; if none does, the ones at the edge. A library that matches the words as
 *  typed beats one that matches only after a spelling correction. */
export function pickGroups(all: FieldGroup[], searched: number, failed = 0): FieldResult {
  const having = (v: SearchResult["verdict"][]) => all.filter((g) => v.includes(g.result.verdict) && g.result.hits.length);
  const asTyped = (gs: FieldGroup[]) => (gs.some((g) => !g.corrected) ? gs.filter((g) => !g.corrected) : gs);
  // the library with the most matching results first (as the scope line counts them), then the closest match
  const inOrder = (gs: FieldGroup[]) => [...gs].sort((a, b) => results(b) - results(a) || strength(b) - strength(a) || (a.lib.slug < b.lib.slug ? -1 : 1));
  // a half-typed last word ("fair") is "typing" in the library that has longer words like it, and that library belongs here
  for (const tier of [["in_domain", "typing"], ["borderline"]] as SearchResult["verdict"][][]) {
    const gs = asTyped(having(tier));
    if (gs.length) return { verdict: tier.find((v) => gs.some((g) => g.result.verdict === v))!, groups: inOrder(gs), searched, failed };
  }
  const empty = all.length > 0 && all.every((g) => g.result.verdict === "empty");
  return { verdict: empty ? "empty" : "out_of_domain", groups: [], searched, failed };
}

/** Start fetching every library's word list (called when the search box gets the focus). */
export function warmFields(libs: FieldLib[]): void { for (const l of libs) void loadIndex(l.snapshot_path); }

/** Search every library. Returns null when `live` says a newer search has started. Throws when no index loads.
 *  `step` hears how many libraries have answered so far. */
export async function searchFields(libs: FieldLib[], query: string, opts: Opts, live: () => boolean, step?: (n: number) => void): Promise<FieldResult | null> {
  let failed = 0, answered = 0;
  const ask = async (lib: FieldLib): Promise<FieldGroup | null> => {
    const index = (await loadIndex(lib.snapshot_path)) as SearchIndex | null;
    if (!index) { failed += 1; return null; }
    await nextTask();                                   // one library per task, so typing stays quick
    if (!live()) return null;
    if (!couldMatch(index, query, opts)) return { lib, result: search(index, query, 1, opts), corrected: null };
    const run = () => forgivingSearch(index, query, 24, opts);
    try { await ensureSlices(index, run); } catch { failed += 1; return null; }
    await nextTask();
    if (!live()) return null;
    const f = run();
    return { lib, result: { ...f.result, verdict: togetherVerdict(index, f.corrected?.to ?? query, f.result) }, corrected: f.corrected };
  };
  const groups = await Promise.all(libs.map((lib) => ask(lib).finally(() => { answered += 1; if (live()) step?.(answered); })));
  if (!live()) return null;
  if (failed === libs.length) throw new Error("no search index loaded");
  return pickGroups(groups.filter((g): g is FieldGroup => g !== null), libs.length - failed, failed);
}

export interface FieldCards { gaps: Map<string, GapDoc>; papers: Map<string, PaperDoc> }
const cards = new Map<string, Promise<FieldCards>>();

/** The cards' own data for one library, fetched when it first has something to show. Only results count: set-aside and
 *  not-yet-checked items live on /gaps in their own sections, never in search. */
export function fieldCards(lib: FieldLib): Promise<FieldCards> {
  let p = cards.get(lib.slug);
  if (!p) {
    const json = (f: string) => fetch(asset(`${lib.snapshot_path}/${f}`)).then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.json(); });
    p = Promise.all([json("opportunities.json"), json("papers.json")]).then(([o, q]) => ({
      gaps: new Map(gapDocs(o).map((g) => [g.slug, g])), papers: new Map(paperDocs(q).map((x) => [x.wid, x])),
    }));
    p.catch(() => cards.delete(lib.slug));
    cards.set(lib.slug, p);
  }
  return p;
}

/* eslint-disable @typescript-eslint/no-explicit-any */
export function gapDocs(file: any): GapDoc[] {
  return (file.items || []).filter((o: any) => {
    const v = o.verdict ?? o.consumer?.verdict ?? null;
    return v === null || v === "genuine";
  }).map((o: any) => ({ slug: o.slug, consumer: o.consumer, dev: { rank: o.rank ?? 0, gap_type: o.gap_type ?? "" } }));
}
export function paperDocs(file: any): PaperDoc[] {
  return (file.items || []).map((p: any) => ({
    wid: p.wid, title: p.title ?? p.wid, year: p.year, abstract_only: p.abstract_only, domain_centrality: p.domain_centrality,
    doi: p.doi ?? null, venue: p.venue ?? null, authors: p.authors ?? null, n_authors: p.n_authors ?? null,
    is_oa: p.is_oa ?? null, excerpt: p.excerpt ?? null,
    dev: { year: p.year, abstract_only: p.abstract_only ?? null, domain_centrality: p.domain_centrality ?? "" },
  }));
}

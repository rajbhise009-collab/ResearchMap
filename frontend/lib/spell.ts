// Typo tolerance for search, run in the browser before the search itself.
//
// search() and its tokenizer stay exactly as they are (they are the twin of backend/app/api/search_index.py, and the
// parity fixtures assert both sides). This module only rewrites the query: when a search does not come back
// in_domain, each word the library does not know is replaced by the closest word it does know, and the search is run
// again. The rewrite is always shown to the reader ("Showing results for …; you typed …"), with a link to search
// exactly what was typed, so a misspelt or off-topic question can never be quietly made to look understood.
//
// The rule (deterministic, no model): a word of 5 or more letters may be off by one edit (a letter added, dropped,
// changed, or two neighbours swapped) from a real form of a library word; a word of 11 or more letters by two. If any
// unfamiliar word of 5 or more letters has no such neighbour, nothing is corrected. The replacement must start with the same
// letter, be a single library word (not a two-word pair), and, among equally close words, the one found in the most
// papers wins.
import type { SearchIndex, SearchResult } from "./types";
import { search, stem } from "./search";

/** Optimal string alignment distance (Damerau-Levenshtein with adjacent swaps), stopping early past `max`. */
export function editDistance(a: string, b: string, max: number): number {
  if (Math.abs(a.length - b.length) > max) return max + 1;
  const m = a.length, n = b.length;
  let prev2 = new Array<number>(n + 1).fill(0);
  let prev = Array.from({ length: n + 1 }, (_, j) => j);
  for (let i = 1; i <= m; i++) {
    const cur = new Array<number>(n + 1);
    cur[0] = i;
    let rowMin = cur[0];
    for (let j = 1; j <= n; j++) {
      const cost = a[i - 1] === b[j - 1] ? 0 : 1;
      let v = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost);
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) v = Math.min(v, prev2[j - 2] + 1);
      cur[j] = v;
      if (v < rowMin) rowMin = v;
    }
    if (rowMin > max) return max + 1;
    prev2 = prev; prev = cur;
  }
  return prev[n];
}

/** A word whose stem is `target` (the index stores stems; the reader should see a word). */
function surface(target: string): string {
  for (const c of [target, target + "s", target + "es", target + "ing", target + "ed"]) if (stem(c) === target) return c;
  return target;
}

const vocabCache = new WeakMap<SearchIndex, Map<string, string[]>>();
function vocabByLetter(index: SearchIndex): Map<string, string[]> {
  let v = vocabCache.get(index);
  if (!v) {
    v = new Map();
    for (const t of Object.keys(index.idf)) {
      if (t.includes("__") || t.length < 4 || !/^[a-z]+$/.test(t)) continue;
      const k = t[0];
      if (!v.has(k)) v.set(k, []);
      v.get(k)!.push(t);
    }
    vocabCache.set(index, v);
  }
  return v;
}

export interface Correction { from: string; to: string; words: Array<[string, string]> }

/** The query with each unknown word replaced by its closest library word, or null when nothing changes. */
export function correctQuery(index: SearchIndex, query: string, keepLast = false): Correction | null {
  const stop = new Set(index.stopwords);
  const syn = index.synonyms;
  const idf = index.idf;
  const vocab = vocabByLetter(index);
  const words: Array<[string, string]> = [];
  let missed = 0;   // unfamiliar words with no close library word
  // keepLast: the last word is still being typed (type-ahead), so it is left to the search's own prefix matching
  const lastAt = keepLast ? query.search(/[A-Za-z]+$/) : -1;
  const to = query.replace(/[A-Za-z]+/g, (w, at: number) => {
    if (at === lastAt) return w;
    const lw = w.toLowerCase();
    if (lw.length < 5 || stop.has(lw) || syn[lw]) return w;
    const s = stem(lw);
    if (s in idf) return w;
    const max = lw.length >= 11 ? 2 : 1;
    // distances are measured between what was typed and real word forms (the library word, or it with the typed
    // word's own ending), never between two stems: stems are short, so "driving" would sit one edit from "deriv"
    const ending = lw.startsWith(s) ? lw.slice(s.length) : "";
    const forms = (t: string) => [t, surface(t), ...(ending && stem(t + ending) === t ? [t + ending] : [])];
    let best: string | null = null, bestD = max + 1, bestForm = "";
    for (const t of vocab.get(lw[0]) ?? []) {
      for (const f of forms(t)) {
        const d = editDistance(lw, f, max);
        if (d < bestD || (d === bestD && best !== null && best !== t && idf[t] < idf[best])) { best = t; bestD = d; bestForm = f; }
      }
    }
    if (!best || bestD > max) { missed++; return w; }
    const fixed = bestForm;
    words.push([w, fixed]);
    return fixed;
  });
  // all or nothing: if any unfamiliar word has no close library word, the question is probably not about this library,
  // and correcting only the other words could make it look understood
  return words.length && !missed ? { from: query, to, words } : null;
}

const RANK: Record<SearchResult["verdict"], number> = { in_domain: 3, typing: 2, borderline: 2, out_of_domain: 1, empty: 0 };

/** search(), and when it does not come back in_domain, the same search with misspellings corrected if that does
 *  better. `corrected` says what was changed, for the page to show. */
export function forgivingSearch(index: SearchIndex, query: string, limit: number,
                                opts: Parameters<typeof search>[3] = {}): { result: SearchResult; corrected: Correction | null } {
  const result = search(index, query, limit, opts);
  if (result.verdict === "in_domain" || result.verdict === "empty") return { result, corrected: null };
  // Still typing: the last word is left alone while the library has something that starts with it. When it has nothing at
  // all, the word is treated as finished, by the same rule Enter uses; otherwise the type-ahead that runs just after a
  // quick Enter replaced the corrected results with "not in this library".
  const keepLast = !!opts.prefixLast && !/\s$/.test(query);
  const c = correctQuery(index, query, keepLast)
    ?? (keepLast && result.verdict === "out_of_domain" && !result.hits.length ? correctQuery(index, query) : null);
  if (!c) return { result, corrected: null };
  const again = search(index, c.to, limit, opts);
  const better = RANK[again.verdict] > RANK[result.verdict]
    || (RANK[again.verdict] === RANK[result.verdict] && again.hits.length > result.hits.length);
  return better ? { result: again, corrected: c } : { result, corrected: null };
}

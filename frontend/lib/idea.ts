// The idea check on /briefs/: a described research idea in, four lists out. It matches words and nothing else: no model,
// no judgement of the idea. It runs in this browser; the text is not sent, stored or put in an address.
//
// The search box's own gate (lib/search.ts) is made for short questions, and refuses most whole sentences. So an idea is
// matched in two steps of its own, over the same indexes:
//   1. Which libraries are about this? A word counts for a library when many of its papers use it and the other
//      libraries' papers do not ("stereotype", "nudge", "mortality"). This needs the word lists only.
//   2. Which of its papers and results hold the idea's words together? One shared word is never enough.
// What is fetched depends on the libraries that match (and, for an export, the papers listed), never on the words themselves: a matching
// library is read whole.
import type { PaperDoc, SearchIndex } from "./types";
import type { GapDoc } from "./types";
import { loadIndex } from "./otherLibraries";
import { stem, tokenizePairs } from "./search";
import { ensureAllSlices } from "./slices";
import { fieldCards, type FieldLib } from "./searchFields";
import { statusForResult } from "./status";

export const MAX_IDEA = 1000;
/** A library covers the idea from `covers` up. From `edge` up it only touches on it, which is said, and is shown only when
 *  no library covers it. Set on example ideas, then checked on others (backend/tests/api/test_idea_check.py). */
const TOGETHER_MIN = 0.18, FIT = { covers: 1.2, edge: 0.7 };
/** Beside the best match, a second library is shown only when it is at least this close to it. */
const NEAR_BEST = 0.5;
/** A question, disagreement or limit is listed only when it holds this much of what the library's fullest one holds. */
const CLOSE_ENOUGH = 0.35;
const LIBRARIES_SHOWN = 3, RESULTS_SHOWN = 4, PAPERS_SHOWN = 8, EDGE_PAPERS = 3;

/** Words any proposal uses, whatever it is about. */
const FILLER = new Set(("aim aims analyse analysis analyze approach assess associated association between better compare compared comparing "
  + "cause caused causes comparison controlled cross data dataset day days determine develop difference differences different does early effect effects "
  + "evaluate examine examining experiment experimental experiments explore exploring find finding findings follow followed following goal group "
  + "groups help helps hypothesis idea impact impacts influence influences interview interviews investigate investigating know large last lasts level levels link links "
  + "long longitudinal lower many matches measure measured measuring method methods minute minutes month months more most new novel paper "
  + "participant participants people person plan planning project proposal propose proposed question raise randomised randomized reduce "
  + "relationship research researcher researchers role sample say sectional short small some studies study studying survey surveys taught teach test "
  + "testing thesis through trial trials understand understanding use used using want week weeks whether would year years").split(" "));

const has = (o: object, k: string) => Object.prototype.hasOwnProperty.call(o, k);

/** The idea's own words for one library: [the word as typed, its stem, the library's words for the same thing]. */
export interface Term { word: string; stem: string; any: string[] }
export function ideaTerms(index: SearchIndex, text: string): Term[] {
  const out = new Map<string, Term>();
  for (const [s, word] of tokenizePairs(text, new Set(index.stopwords), index.synonyms)) {
    if (FILLER.has(word) || out.has(s)) continue;
    out.set(s, { word, stem: s, any: [s, ...(has(index.synonyms, word) ? index.synonyms[word] : []).map(stem)] });
  }
  return [...out.values()];
}

/** The share of a library's papers and results that use a word (the inverse of build_index's idf). */
function share(index: SearchIndex, s: string): number {
  return has(index.idf, s) ? Math.max(0, ((index.n_docs + 1) / Math.exp(index.idf[s]) - 0.5) / index.n_docs) : 0;
}

/** How much the idea is about this library's subject. Each word used at least twice as often here as in the other libraries
 *  counts: by how much more often (log), and less when few papers here use it (half weight at 5 in 100). `words`: the
 *  ones that counted, strongest first. */
export function aboutness(index: SearchIndex, others: SearchIndex[], text: string): { score: number; words: Term[] } {
  const rows = ideaTerms(index, text).map((t) => {
    const v = Math.max(...t.any.map((s) => {
      const here = share(index, s);
      const lift = here / (others.reduce((a, o) => a + share(o, s), 0) / Math.max(1, others.length) + 0.005);
      return here >= 0.01 && lift >= 2 ? (here / (here + 0.05)) * Math.log(lift) : 0;
    }));
    return { t, v };
  }).filter((x) => x.v > 0).sort((a, b) => b.v - a.v);
  return { score: rows.reduce((a, x) => a + x.v, 0), words: rows.map((x) => x.t) };
}

export interface Match { ref: string; type: string; score: number; words: string[] }
/** The library's papers and results that hold at least two of the idea's words (one of them about the subject), the
 *  fullest match first. `together`: how much of the idea the five best hold, 0 to 1. */
export function heldTogether(index: SearchIndex, text: string, subject: Term[]): { together: number; matches: Match[] } {
  const terms = ideaTerms(index, text);
  const weight = terms.map((t) => { const k = t.any.filter((s) => has(index.idf, s)).map((s) => index.idf[s]); return k.length ? Math.min(...k) : index.max_idf; });
  const total = weight.reduce((a, b) => a + b, 0) || 1;
  const about = new Set(subject.map((t) => t.stem));
  const matches: Match[] = [];
  for (const d of index.docs) {
    let held = 0, strength = 0, onSubject = false;
    const words: string[] = [];
    terms.forEach((t, i) => {
      const w = Math.max(0, ...t.any.filter((s) => has(d.terms, s)).map((s) => d.terms[s]));
      if (!w) return;
      held += weight[i]; strength += weight[i] * w; words.push(t.word);
      if (about.has(t.stem)) onSubject = true;
    });
    if (words.length >= 2 && onSubject) matches.push({ ref: d.ref, type: d.type, score: (held + strength) / total, words });
  }
  matches.sort((a, b) => b.score - a.score || (a.ref < b.ref ? -1 : 1));
  const best = matches.slice(0, 5);
  return { together: best.length < 3 ? 0 : best.reduce((a, m) => a + m.score, 0) / 5, matches };
}

export interface ResultRow { gap: GapDoc; lib: FieldLib; words: string[]; score: number }
export interface PaperRow { paper: PaperDoc; lib: FieldLib; words: string[]; score: number }
export type IdeaResult =
  | { kind: "short" }
  | { kind: "none"; failed: number }
  | { kind: "found"; edge: boolean; libs: FieldLib[]; open: ResultRow[]; disagree: ResultRow[]; limits: ResultRow[]; papers: PaperRow[]; failed: number };

const nextTask = () => new Promise<void>((go) => setTimeout(go, 0));

/** The libraries an idea is about, best first, with what each holds; `edge` when none covers it: then only the closest one.
 *  Pure: everything is already loaded. */
export function pickLibraries<L>(rows: Array<{ lib: L; about: number; together: number; matches: Match[] }>): { edge: boolean; picked: Array<{ lib: L; fit: number; matches: Match[] }> } {
  const fits = rows.filter((r) => r.together >= TOGETHER_MIN && r.about * r.together >= FIT.edge)
    .map((r) => ({ lib: r.lib, fit: r.about * r.together, matches: r.matches })).sort((a, b) => b.fit - a.fit);
  const edge = !fits.length || fits[0].fit < FIT.covers;
  return { edge, picked: fits.filter((r) => r.fit >= NEAR_BEST * fits[0].fit && (edge || r.fit >= FIT.covers)).slice(0, edge ? 1 : LIBRARIES_SHOWN) };
}

/** Check an idea against every library. Null when `live` says a newer check has started; throws when nothing loads. */
export async function checkIdea(libs: FieldLib[], text: string, live: () => boolean): Promise<IdeaResult | null> {
  const loaded = await Promise.all(libs.map(async (lib) => ({ lib, index: (await loadIndex(lib.snapshot_path)) as SearchIndex | null })));
  const ready = loaded.filter((x): x is { lib: FieldLib; index: SearchIndex } => !!x.index);
  let failed = libs.length - ready.length;
  if (!ready.length) throw new Error("no search index loaded");
  if (ideaTerms(ready[0].index, text).length < 2) return { kind: "short" };
  const rows: Array<{ lib: FieldLib; about: number; together: number; matches: Match[] }> = [];
  for (const { lib, index } of ready) {
    const a = aboutness(index, ready.filter((x) => x.lib !== lib).map((x) => x.index), text);
    if (a.score * 2 < FIT.edge) continue;             // `together` is never over 2, so it cannot fit
    try { await ensureAllSlices(index); } catch { failed += 1; continue; }
    await nextTask();                                   // one library per task, so the page stays quick
    if (!live()) return null;
    rows.push({ lib, about: a.score, ...heldTogether(index, text, a.words) });
  }
  const { edge, picked } = pickLibraries(rows);
  if (!picked.length) { if (!rows.length && failed) throw new Error("libraries did not load"); return { kind: "none", failed }; }
  const open: ResultRow[] = [], disagree: ResultRow[] = [], limits: ResultRow[] = [], papers: PaperRow[] = [];
  for (const { lib, fit, matches } of picked) {
    const cards = await fieldCards(lib);
    const fullest = matches.find((m) => m.type !== "paper" && cards.gaps.has(m.ref))?.score ?? 0;
    for (const m of matches) {
      const row = { lib, words: m.words, score: m.score * (fit / picked[0].fit) };
      if (m.type === "paper") { const p = cards.papers.get(m.ref); if (p) papers.push({ paper: p, ...row }); continue; }
      const gap = cards.gaps.get(m.ref);
      if (!gap || m.score < CLOSE_ENOUGH * fullest) continue;
      const s = statusForResult(gap.consumer.kind_id, gap.consumer.verdict, gap.consumer.headline);
      (s === "open" ? open : s === "real" ? disagree : s === "limit" ? limits : null)?.push({ gap, ...row });
    }
  }
  if (!live()) return null;
  const top = <T extends { score: number }>(xs: T[], n: number) => xs.sort((a, b) => b.score - a.score).slice(0, n);
  const seen = new Set<string>();                       // a paper held by two libraries is listed once
  const once = papers.sort((a, b) => b.score - a.score).filter((p) => !seen.has(p.paper.wid) && !!seen.add(p.paper.wid));
  // at the edge the matches may be about something else: a few papers to look at, and no list that reads like an answer
  if (edge) return { kind: "found", edge, libs: picked.map((p) => p.lib), open: [], disagree: [], limits: [], papers: once.slice(0, EDGE_PAPERS), failed };
  return { kind: "found", edge, libs: picked.map((p) => p.lib), open: top(open, RESULTS_SHOWN), disagree: top(disagree, RESULTS_SHOWN),
    limits: top(limits, RESULTS_SHOWN), papers: once.slice(0, PAPERS_SHOWN), failed };
}

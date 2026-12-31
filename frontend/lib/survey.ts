// Facts the Survey pages draw, read at build time from the exported data files. Nothing here is typed
// by hand: every count, date and measured figure comes from public/data.
import { waitingPairs } from "./pairTitle";
import fs from "fs";
import path from "path";
import { getLibraries, getSiteFacts, readFromLibrary } from "./data";
import { getRecords, getRecord, plain, plainCheck, statusOf, type RecordSummary, type QuestionRecord } from "./records";
import type { LibraryManifest } from "./types";

const DATA = path.join(process.cwd(), "public", "data");
function readOptional<T>(rel: string): T | null {
  const f = path.join(DATA, rel);
  return fs.existsSync(f) ? (JSON.parse(fs.readFileSync(f, "utf8")) as T) : null;
}
export const libOf = (slug: string): LibraryManifest | undefined => getLibraries().libraries.find((l) => l.slug === slug);

export interface PaperInfo { wid: string; title: string; year: number | null; venue: string | null; doi: string | null;
                             fullText: boolean; abstract: string }
export function paperInfo(lib: LibraryManifest, wid: string): PaperInfo {
  let p: { title?: string; year?: number | string; venue?: string; doi?: string; input_source?: string; abstract?: string } = {};
  try { p = readFromLibrary(lib, `paper/${wid}.json`); } catch { /* page missing */ }
  return { wid, title: p.title ?? wid, year: p.year ? Number(p.year) : null, venue: p.venue ?? null, doi: p.doi ?? null,
           fullText: p.input_source === "fulltext", abstract: p.abstract ?? "" };
}

interface Card {
  gap_type?: string; a_paper_id?: string; b_paper_id?: string; a_text?: string; b_text?: string;
  component_scores?: { near_later?: number; years_unfollowed?: number };
  /** Later papers actually read against an open question (the closest few); absent where it was not recorded. */
  compared_papers?: number;
  supporting_papers?: Array<{ paper_id: string; year?: number | null; title?: string }>;
  cites_both?: { query_date: string; total: number; top: Array<{ wid: string; title?: string | null; year?: number | null;
                 cited_by_count?: number; venue?: string | null; doi?: string | null }> } | null;
  evidence_trail?: Array<{ kind: string; text?: string | null; paper_id?: string | null }>;
  consumer?: { verdict_reason?: string | null };
}
export function readCard(lib: LibraryManifest, slug: string): Card | null {
  try { return readFromLibrary<Card>(lib, `opportunity/${slug}.json`); } catch { return null; }
}
const widOf = (pid: string) => pid.replace(/^openalex:/, "").split(":")[0];

// ---- what the map marks -----------------------------------------------------------------

export interface KindCounts { open: number; real: number; limits: number; methods: number }
export function kindCounts(): KindCounts {
  const rs = getRecords().filter((r) => r.status === "listed");
  let methods = 0;
  for (const l of getLibraries().libraries) {
    try {
      methods += readFromLibrary<{ items: Array<{ gap_type: string; verdict: string | null }> }>(l, "opportunities.json")
        .items.filter((i) => i.gap_type === "method_transfer" && !i.verdict).length;
    } catch { /* none */ }
  }
  return { open: rs.filter((r) => r.kind === "open question").length,
           real: rs.filter((r) => r.kind === "disagreement" && r.verdict === "genuine").length,
           limits: rs.filter((r) => r.kind === "limitation").length, methods };
}

// ---- the follow-up check's measured precision -------------------------------------------

export interface FollowUp { precision: number; pct: number; n: number | null; by: string; measuredOn: string }
/** The measurement of the matcher the site actually uses (accuracy.json, measurements[].used_on_site). */
export function followUpCheck(): FollowUp | null {
  const a = readOptional<{ measurements: Array<{ method: string; measured_on: string; used_on_site: string;
    rows: Array<{ matcher: string; precision: number }> }> }>("accuracy.json");
  const m = a?.measurements?.[0];
  const row = m?.rows.find((r) => r.matcher === m.used_on_site);
  if (!m || !row) return null;
  const n = /^(\d+) /.exec(m.method)?.[1];
  return { precision: row.precision, pct: Math.round(row.precision * 100), n: n ? Number(n) : null,
           by: "in a build session; no person is recorded as the labeller, and it is not expert review", measuredOn: m.measured_on };
}

// ---- the featured open question (drawn by code each week; not a ranking) -----------------

export interface Featured {
  record: QuestionRecord; lib: LibraryManifest; source: PaperInfo | null; sinceYear: number | null; later: number | null; compared: number | null;
}
export function featuredOpen(): Featured | null {
  const h = readOptional<{ items: Array<{ slot: string; qid: string }> }>("highlights.json");
  const pick = h?.items.find((i) => i.slot === "open-question");
  const rec = pick ? getRecord(pick.qid) : null;
  if (!rec || rec.status !== "listed") return null;
  const lib = libOf(rec.library);
  if (!lib) return null;
  const card = rec.result_slug ? readCard(lib, rec.result_slug) : null;
  const src = card?.supporting_papers?.[0];
  return { record: rec, lib, source: rec.paper_ids[0] ? paperInfo(lib, rec.paper_ids[0]) : null,
           sinceYear: src?.year ?? (rec.paper_ids[0] ? paperInfo(lib, rec.paper_ids[0]).year : null),
           later: card?.component_scores?.near_later ?? null, compared: card?.compared_papers ?? null };
}

// ---- the specimen disagreement ----------------------------------------------------------

export interface Specimen {
  record: RecordSummary; lib: LibraryManifest; qid: string; title: string;
  a: { paper: PaperInfo; claim: string }; b: { paper: PaperInfo; claim: string }; citesBoth: number | null;
}
export function specimens(): Specimen[] {
  const out: Specimen[] = [];
  const dis = getRecords().filter((r) => r.kind === "disagreement" && r.verdict === "genuine" && r.status === "listed")
    .sort((x, y) => y.events - x.events || x.qid.localeCompare(y.qid));
  for (const r of dis) {
    const lib = libOf(r.library);
    const rec = getRecord(r.qid);
    const card = lib && rec?.result_slug ? readCard(lib, rec.result_slug) : null;
    if (!lib || !card?.a_paper_id || !card?.b_paper_id || !card.a_text || !card.b_text) continue;
    out.push({ record: r, lib, qid: r.qid, title: plain(r.title),
      a: { paper: paperInfo(lib, widOf(card.a_paper_id)), claim: plain(card.a_text) },
      b: { paper: paperInfo(lib, widOf(card.b_paper_id)), claim: plain(card.b_text) },
      citesBoth: card.cites_both?.total ?? null });
  }
  return out;
}

// ---- the weekly log ---------------------------------------------------------------------

export interface WeekEvent { date: string; qid: string; title: string; status: "open" | "partly" | "addressed" | "limit" | "real" | "less-sure" | "set-aside" | "unchecked" | "study-note" | "gone";
                            label: string; line: string; library: string; titleFull?: string; more?: number }
/** Events that change the record but not its status: named for what they are, drawn with the status the record has now. */
const OTHER_EVENTS: Record<string, string> = { label: "Label updated", correction: "Correction noted", erratum: "Erratum noted",
  "queued for review": "Queued for review", "listed again": "Listed again" };

export function latestEvents(n = 4, library?: string): WeekEvent[] {
  const evs: WeekEvent[] = [];
  for (const r of getRecords()) {
    if (library && r.library !== library) continue;
    const rec = getRecord(r.qid);
    if (!library && statusOf(rec, rec.history) === "study-note") continue;   // one study's own to-do: in its library's changes only
    for (const e of rec.history) {
      if (!e.date) continue;
      const d = e.detail.toLowerCase();
      let status: WeekEvent["status"] = "open", label = "Newly open";
      if (e.event === "status changed") {
        status = d.startsWith("now addressed") ? "addressed" : d.startsWith("partly") ? "partly" : d.startsWith("study-specific note") ? "study-note" : "gone";
        label = status === "addressed" ? "Addressed" : status === "partly" ? "Partly addressed" : status === "study-note" ? "Study-specific note" : "No longer listed";
      } else if (e.event.includes("evidence")) { status = statusOf(rec, rec.history) as WeekEvent["status"]; label = e.event === "evidence changed" ? "Evidence changed" : "Evidence added"; }
      else if (e.event === "no longer listed") { status = "gone"; label = "No longer listed"; }
      else if (OTHER_EVENTS[e.event]) { status = statusOf(rec, rec.history) as WeekEvent["status"]; label = OTHER_EVENTS[e.event]; }
      else if (rec.kind === "limitation") { status = "limit"; label = "Newly recurring"; }
      else if (rec.kind === "disagreement") {
        // status, not kind, decides the glyph: only a hand-checked real one is drawn as real
        const st = statusOf(rec);
        status = st === "real" || st === "less-sure" || st === "set-aside" ? st : "unchecked";
        label = status === "unchecked" ? "Flagged, not yet checked" : e.event === "first listed" ? "Newly listed" : "Checked";
      }
      evs.push({ date: e.date, qid: rec.qid, title: plain(rec.title), titleFull: rec.title_full ? plain(rec.title_full) : undefined, status, label, line: plain(plainCheck(e.detail)), library: rec.library });
    }
  }
  // newest first; on one date, pairs set aside or not checked come last, and a change in the evidence comes before housekeeping (a new label, a place in a queue)
  const quiet = (e: WeekEvent) => Number(e.label === OTHER_EVENTS.label || e.label === OTHER_EVENTS["queued for review"]);
  const last = (e: WeekEvent) => Number(e.status === "unchecked" || e.status === "less-sure" || e.status === "set-aside");
  evs.sort((a, b) => b.date.localeCompare(a.date) || last(a) - last(b) || quiet(a) - quiet(b) || a.qid.localeCompare(b.qid));
  if (library) return evs.slice(0, n);
  // across every library: the same change to many records of one library on one day is one line, with its count
  const groups = new Map<string, WeekEvent[]>();
  for (const e of evs) { const k = `${e.date}|${e.label}|${e.library}`; groups.set(k, [...(groups.get(k) ?? []), e]); }
  return [...groups.values()].slice(0, n).map((g) => (g.length === 1 ? g[0] : { ...g[0], more: g.length - 1 }));
}

// ---- libraries --------------------------------------------------------------------------

export interface Tile { slug: string; name: string; short: string; papers: number; open: number; real: number; limits: number;
                        methods: number; notAdvice: boolean }
export function libraryTiles(): Tile[] {
  const facts = getSiteFacts().libraries;
  const rs = getRecords().filter((r) => r.status === "listed");
  return getLibraries().libraries.map((l) => {
    const f = facts.find((x) => x.slug === l.slug);
    const mine = rs.filter((r) => r.library === l.slug);
    let methods = 0;
    try {
      methods = readFromLibrary<{ items: Array<{ gap_type: string; verdict: string | null }> }>(l, "opportunities.json")
        .items.filter((i) => i.gap_type === "method_transfer" && !i.verdict).length;
    } catch { /* none */ }
    return { slug: l.slug, name: l.name, short: l.name, papers: f?.papers ?? l.n_papers,
      open: mine.filter((r) => r.kind === "open question").length,
      real: mine.filter((r) => r.kind === "disagreement" && r.verdict === "genuine").length,
      limits: mine.filter((r) => r.kind === "limitation").length, methods, notAdvice: !!l.not_advice_note };
  });
}

export const plural = (n: number, one: string, many = one + "s") => `${n.toLocaleString("en")} ${n === 1 ? one : many}`;

// ---- the other specimens ----------------------------------------------------------------

export function limitSpecimen(): { record: QuestionRecord; lib: LibraryManifest } | null {
  const r = getRecords().filter((x) => x.kind === "limitation" && x.status === "listed")
    .sort((a, b) => b.events - a.events || a.qid.localeCompare(b.qid))[0];
  const lib = r ? libOf(r.library) : undefined;
  return r && lib ? { record: getRecord(r.qid), lib } : null;
}
export function methodSpecimen(): { slug: string; headline: string; lib: LibraryManifest } | null {
  for (const l of getLibraries().libraries) {
    try {
      const it = readFromLibrary<{ items: Array<{ slug: string; gap_type: string; verdict: string | null;
        consumer?: { headline?: string } }> }>(l, "opportunities.json").items
        .find((i) => i.gap_type === "method_transfer" && !i.verdict);
      if (it) return { slug: it.slug, headline: plain(it.consumer?.headline ?? "A method that might transfer"), lib: l };
    } catch { /* none */ }
  }
  return null;
}

/** The first library whose disagreement check came back empty: a "0" worth showing. */
export function emptyCheck(): { library: string; classified: number } | null {
  for (const f of getSiteFacts().libraries) {
    const d = f.disagreement_check;
    if (d && d.confirmed === 0 && d.classified > 0 && !waitingPairs(f)) return { library: f.name, classified: d.classified };
  }
  return null;
}

/** A real abstract sentence with the words an extracted claim shares with it, as one run, for the highlighter. */
export function highlightedSentence(claim: string, abstract: string): { before: string; hit: string; after: string } | null {
  const norm = (w: string) => w.toLowerCase().replace(/[^a-z0-9-]/g, "");
  const cw = new Set(claim.split(/\s+/).map(norm).filter((w) => w.length > 3));
  let best: { s: string; score: number } | null = null;
  for (const s of abstract.split(/(?<=[.!?])\s+(?=[A-Z0-9])/)) {
    const ws = s.split(/\s+/);
    const score = ws.filter((w) => cw.has(norm(w))).length;
    if (ws.length <= 45 && score >= 3 && (!best || score > best.score)) best = { s, score };
  }
  if (!best) return null;
  const ws = best.s.split(/\s+/);
  let bi = 0, bl = 0, i = 0;
  while (i < ws.length) {
    if (!cw.has(norm(ws[i]))) { i++; continue; }
    let j = i;
    while (j < ws.length && (cw.has(norm(ws[j])) || (j + 1 < ws.length && cw.has(norm(ws[j + 1])) && j > i))) j++;
    if (j - i > bl) { bi = i; bl = j - i; }
    i = Math.max(j, i + 1);
  }
  if (bl < 2) return null;
  return { before: ws.slice(0, bi).join(" "), hit: ws.slice(bi, bi + bl).join(" "), after: ws.slice(bi + bl).join(" ") };
}

// ---- how one open question was found, for the drawing (GapTrace.tsx) ----------------------

export interface GapTraceData {
  slug: string; qid: string | null; question: string; lib: LibraryManifest; source: PaperInfo; year: number;
  /** Papers in the library published after the source, by year, every year from the next one to the library's newest. */
  years: Array<{ year: number; n: number }>;
  later: number;
  /** Of those, how many work on closely related topics (the scorer's own count). Which ones they are is not published. */
  near: number;
  /** Later papers actually read against it; null where it was not recorded. */
  compared: number | null;
}
/** The published facts behind an open question, or null when one is missing or they do not agree with each other. */
export function gapTrace(lib: LibraryManifest, slug: string, qid: string | null = null): GapTraceData | null {
  const card = readCard(lib, slug) as (Card & { consumer?: { headline?: string } }) | null;
  const src = card?.gap_type === "unfollowed_future_work" ? card.supporting_papers?.[0] : undefined;
  const near = card?.component_scores?.near_later;
  if (!card || !src?.year || !near) return null;
  const year = src.year;
  const all = libraryYears(lib);
  const last = Math.max(...all.keys());
  const years = Array.from({ length: last - year }, (_, i) => ({ year: year + 1 + i, n: all.get(year + 1 + i) ?? 0 }));
  const later = years.reduce((n, y) => n + y.n, 0);
  if (!later || near > later) return null;
  return { slug, qid, question: plain(card.consumer?.headline ?? ""), lib, source: paperInfo(lib, widOf(src.paper_id)), year, years, later, near, compared: card.compared_papers ?? null };
}
const yearsCache = new Map<string, Map<number, number>>();
/** How many papers a library holds from each year. */
function libraryYears(lib: LibraryManifest): Map<number, number> {
  let m = yearsCache.get(lib.slug);
  if (!m) {
    m = new Map();
    for (const x of readFromLibrary<{ items: Array<{ year?: number | null }> }>(lib, "papers.json").items) if (x.year) m.set(x.year, (m.get(x.year) ?? 0) + 1);
    yearsCache.set(lib.slug, m);
  }
  return m;
}
/** The year of the paper that raised an open question. */
export function sourceYear(qid: string): number | null {
  const r = getRecord(qid);
  const lib = r ? libOf(r.library) : undefined;
  return lib && r.result_slug ? readCard(lib, r.result_slug)?.supporting_papers?.[0]?.year ?? null : null;
}
/** The open questions in this week's draw (highlights.json: rotated by code, not a ranking). */
export function drawnTraces(): GapTraceData[] {
  const h = readOptional<{ items: Array<{ slot: string; qid: string }> }>("highlights.json");
  return (h?.items ?? []).filter((i) => i.slot.startsWith("open-question")).flatMap((i) => {
    const r = getRecord(i.qid);
    const lib = r?.status === "listed" ? libOf(r.library) : undefined;
    const t = lib && r.result_slug ? gapTrace(lib, r.result_slug, r.qid) : null;
    return t ? [t] : [];
  });
}

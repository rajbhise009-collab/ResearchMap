// Links between pages, worked out by code at build time from the question records: a paper's questions, a question's
// closest neighbours, the records a library page points to first, and the results no record covers. Nothing here is published as data or feeds a score.
import { getLibraries, readFromLibrary } from "./data";
import { getRecord, getRecords, statusOf, type QuestionRecord, type RecordSummary, type StatusKey } from "./records";

/** Records that are counted on the site: disagreements that stand, open questions, recurring limits. */
const COUNTED: StatusKey[] = ["real", "open", "limit"];
const ORDER: StatusKey[] = ["real", "open", "limit", "partly", "addressed", "less-sure"];
export const isCountedStatus = (s: StatusKey) => COUNTED.includes(s);
export const isCounted = (r: RecordSummary) => isCountedStatus(statusOf(r));

export interface LinkedRecord { qid: string; title: string; titleFull?: string; status: StatusKey }
const linked = (r: QuestionRecord): LinkedRecord => ({ qid: r.qid, title: r.title, titleFull: r.title_full, status: statusOf(r, r.history) });

let full: Map<string, QuestionRecord> | null = null;
function all(): Map<string, QuestionRecord> {
  return full ??= new Map(getRecords().map((r) => [r.qid, getRecord(r.qid)]));
}

let byPaper: Map<string, LinkedRecord[]> | null = null;
/** The question records a paper is part of: the counted ones first, then questions a later paper took up and pairs that
 *  are less sure. Pairs set aside, repeated or not checked are left out. */
export function recordsOfPaper(wid: string): LinkedRecord[] {
  if (!byPaper) {
    byPaper = new Map();
    for (const r of all().values()) {
      const l = linked(r);
      if (ORDER.includes(l.status)) for (const w of new Set(r.paper_ids.map((x) => x.toUpperCase()))) byPaper.set(w, [...(byPaper.get(w) ?? []), l]);
    }
    for (const list of byPaper.values()) list.sort((a, b) => ORDER.indexOf(a.status) - ORDER.indexOf(b.status) || (a.qid < b.qid ? -1 : 1));
  }
  return byPaper.get(wid.toUpperCase()) ?? [];
}

const SMALL = new Set("a an and are as at be by can do does for from have how if in into is it its less more not of on or same separate so some team teams than that the their them these they this to very was wall were what when which while who why will with ran".split(" "));
const words = (s: string) => new Set((s.toLowerCase().match(/[a-z]{3,}/g) ?? []).filter((w) => !SMALL.has(w)).map((w) => w.replace(/s$/, "")));

let index: Map<string, { rows: Array<{ r: QuestionRecord; w: Set<string> }>; df: Map<string, number> }> | null = null;
function libraryIndex(slug: string) {
  if (!index) {
    index = new Map();
    for (const s of [...getRecords()].sort((a, b) => (a.qid < b.qid ? -1 : 1))) {
      if (!isCounted(s)) continue;
      const e = index.get(s.library) ?? { rows: [], df: new Map<string, number>() };
      const w = words(s.title);
      e.rows.push({ r: all().get(s.qid)!, w });
      for (const x of w) e.df.set(x, (e.df.get(x) ?? 0) + 1);
      index.set(s.library, e);
    }
  }
  return index.get(slug) ?? { rows: [], df: new Map<string, number>() };
}

/** The counted records of the same library closest to this one: papers in common first, then rare words in common. The
 *  last two places go to the next records in the list, so that every record is linked from others. `skip`: ids the page
 *  already links. */
export function closestRecords(r: QuestionRecord, n: number, skip: string[] = []): LinkedRecord[] {
  const { rows, df } = libraryIndex(r.library);
  const mine = words(r.title), papers = new Set(r.paper_ids);
  const others = rows.filter((x) => x.r.qid !== r.qid && !skip.includes(x.r.qid)).map((x) => ({ r: x.r,
    score: 10 * x.r.paper_ids.filter((p) => papers.has(p)).length
      + [...x.w].filter((w) => mine.has(w)).reduce((sum, w) => sum + Math.log(1 + rows.length / (df.get(w) ?? 1)), 0) }));
  const at = others.findIndex((x) => x.r.qid > r.qid);
  const next = [...others.slice(Math.max(at, 0)), ...others.slice(0, Math.max(at, 0))].slice(0, 2);
  const close = others.filter((x) => !next.includes(x)).sort((a, b) => b.score - a.score || (a.r.qid < b.r.qid ? -1 : 1)).slice(0, n - next.length);
  return [...close, ...next].map((x) => linked(x.r));
}

/** The records a library page links to first: disagreements that stand, then open questions, then recurring limits, each
 *  in the order the library's results already have. */
export function firstRecords(slug: string, n = 9): LinkedRecord[] {
  const lib = getLibraries().libraries.find((l) => l.slug === slug);
  if (!lib) return [];
  const rank = new Map(readFromLibrary<{ items: Array<{ slug: string }> }>(lib, "opportunities.json").items.map((o, i) => [o.slug, i]));
  const rows = libraryIndex(slug).rows.map((x) => x.r)
    .sort((a, b) => (rank.get(a.result_slug) ?? 1e9) - (rank.get(b.result_slug) ?? 1e9) || (a.qid < b.qid ? -1 : 1));
  const of = (s: StatusKey) => rows.filter((r) => statusOf(r) === s);
  const limits = of("limit").slice(0, 2), real = of("real").slice(0, n - limits.length);
  return [...real, ...of("open").slice(0, n - limits.length - real.length), ...limits].map(linked);
}

/** A library's results that no question record covers and that did not leave it: mostly method leads the AI check set aside. Their
 *  pages stay open, so the library page lists them; they are not counted as results. */
export function leadsWithoutRecord(slug: string): Array<{ slug: string; title: string }> {
  const lib = getLibraries().libraries.find((l) => l.slug === slug)!;
  const has = new Set(getRecords().map((r) => r.result_path?.split("/")[2]));
  return readFromLibrary<{ items: Array<{ slug: string; consumer: { headline: string } }> }>(lib, "opportunities.json").items
    .filter((o) => !has.has(o.slug)).map((o) => ({ slug: o.slug, title: o.consumer.headline }));
}

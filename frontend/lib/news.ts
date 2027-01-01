// What is new, from the dates in the data and nothing else: the feed (/feed.xml) and "New this week" (/updates/). Build time only.
import { absUrl } from "./site";
import { getRecord, getRecords, plain, statusOf } from "./records";
import { latestEvents, type WeekEvent } from "./survey";
import { TOPICS, type Topic } from "./topics";

export interface FeedItem { date: string; url: string; title: string; text: string; kind: "New disagreement" | "New topic page" }

/** The newest topic pages and disagreements. A disagreement is dated by the check that first let it stand. */
export function feedItems(n = 40): FeedItem[] {
  const pairs = getRecords().filter((r) => r.kind === "disagreement" && statusOf(r) === "real").flatMap((r): FeedItem[] => {
    const rec = getRecord(r.qid), stood = rec.history.find((h) => h.event === "audited" && /^Audit verdict: genuine\b/.test(h.detail));
    const said = [...rec.history].reverse().map((h) => /^Audit verdict: genuine\. Checked by AI against [^:]*: (.+)$/.exec(plain(h.detail))?.[1]).find(Boolean);
    return stood?.date ? [{ date: stood.date.slice(0, 10), url: absUrl(`/q/${r.qid}/`), title: plain(rec.title_full ?? rec.title), text: said ?? "Two papers answer this question differently.", kind: "New disagreement" }] : [];
  });
  const topics = TOPICS.map((t): FeedItem => ({ date: t.published, url: absUrl(`/topics/${t.slug}/`), title: t.question, text: t.answer, kind: "New topic page" }));
  return [...topics, ...pairs].sort((a, b) => b.date.localeCompare(a.date) || a.url.localeCompare(b.url)).slice(0, n);
}

/** Changes that are news to a reader; a second check, a new label or a place in a queue is not. */
const NEWS = new Set(["Newly open", "Newly recurring", "Newly listed", "Partly addressed", "Addressed", "No longer listed"]);

/** The seven days up to the latest dated change, so the list never claims a week in which nothing was recorded. */
export function newThisWeek(): { from: string; to: string; topics: Topic[]; records: WeekEvent[] } {
  const all = latestEvents(400).filter((e) => NEWS.has(e.label));
  const to = [...TOPICS.map((t) => t.published), ...all.map((e) => e.date.slice(0, 10))].sort().pop()!;
  const from = new Date(Date.parse(`${to}T00:00:00Z`) - 6 * 86_400_000).toISOString().slice(0, 10);
  return { from, to, topics: TOPICS.filter((t) => t.published >= from), records: all.filter((e) => e.date.slice(0, 10) >= from).slice(0, 6) };
}

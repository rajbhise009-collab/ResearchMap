// Watch a question, with no account. Browser-only: the list lives in this browser's localStorage and
// nothing is sent anywhere. A question's dated history (public/data/questions/<qid>.json) is compared
// with the day it was first watched, so "what changed" needs no server.
import { asset } from "./basePath";
import { getLibraries } from "./prefetch";
import { pairTitle, pairWids, unnamedPair } from "./pairTitle";
import { plainCheck } from "./status";

export const WATCH_KEY = "rm.watch.v1";
export const WATCH_EVENT = "researchmap:watch";
export type Watched = Record<string, { since: string }>;   // qid -> date first watched

export function readWatched(): Watched {
  try { return JSON.parse(localStorage.getItem(WATCH_KEY) ?? "{}"); } catch { return {}; }
}
export function isWatched(qid: string): boolean { return !!readWatched()[qid]; }
export function toggleWatch(qid: string): boolean {
  const w = readWatched();
  if (w[qid]) delete w[qid]; else w[qid] = { since: new Date().toISOString().slice(0, 10) };
  try { localStorage.setItem(WATCH_KEY, JSON.stringify(w)); } catch { /* private mode: lasts for this page only */ }
  window.dispatchEvent(new Event(WATCH_EVENT));
  return !!w[qid];
}

/** A record's title in the browser: a pair without a title of its own is named by its two papers, as on its own page. */
export async function recordTitle(q: { title: string; verdict?: string | null; library: string; result_path?: string | null }): Promise<string> {
  if (!unnamedPair(q.verdict, q.title)) return String(q.title);
  const base = (await getLibraries())?.libraries.find((l) => l.slug === q.library)?.snapshot_path;
  const [a, b] = await Promise.all(pairWids(q.result_path).map((w) =>
    fetch(asset(`${base}/paper/${w}.json`)).then((r) => (r.ok ? r.json() : null)).catch(() => null)));
  return pairTitle(a, b, q.verdict, q.title) ?? String(q.title);
}

export interface Change { qid: string; title: string; events: Array<{ date: string; event: string; detail: string }> }
/** Watched questions with history events dated after the day they were first watched. */
export async function changesSince(): Promise<{ watching: Array<{ qid: string; title: string }>; changed: Change[] }> {
  const w = readWatched();
  const rows = await Promise.all(Object.entries(w).map(async ([qid, { since }]) => {
    try {
      const q = await fetch(asset(`/data/questions/${qid}.json`)).then((r) => (r.ok ? r.json() : null));
      if (!q) return null;
      return { qid, title: await recordTitle(q), events: (q.history || []).filter((e: { date: string | null }) => e.date && e.date > since)
        .map((e: { detail: string }) => ({ ...e, detail: plainCheck(e.detail ?? "") })) };
    } catch { return null; }
  }));
  const ok = rows.filter((r): r is NonNullable<typeof r> => !!r);
  return { watching: ok.map((r) => ({ qid: r.qid, title: r.title })), changed: ok.filter((r) => r.events.length) };
}

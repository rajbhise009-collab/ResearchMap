import "../components/pages.css";
import "../components/launch.css";
import Link from "next/link";
import type { Metadata } from "next";
import { getLibraries } from "../../lib/data";
import { getRecord, getRecords, plain, statusOf, statusWord, STATUS, type StatusKey } from "../../lib/records";
import { pageMeta } from "../../lib/meta";
import { sourceYear } from "../../lib/survey";
import QuestionsClient from "./QuestionsClient";

export const metadata: Metadata = pageMeta({
  title: "Open research questions and disagreements",
  description: "Every open question, disagreement and limitation ResearchMap tracks, each with a stable record, "
    + "a status in words and a dated history.",
  path: "/questions/",
});

const TURN: StatusKey[] = ["real", "open", "limit"];
const RANK: Record<StatusKey, number> = { real: 0, open: 0, limit: 0, partly: 1, addressed: 1, "less-sure": 2, "set-aside": 3, gone: 4, "study-note": 4, unchecked: 5 };

export default function QuestionsPage() {
  const libs = getLibraries().libraries.map((l) => ({ slug: l.slug, name: l.name }));
  // What stands comes first, the three kinds in turn so none is buried under another; then what a later paper took up,
  // less sure pairs, pairs set aside, what has left the lists, and pairs nobody has checked last.
  const seen: Record<string, number> = {};
  const turn = (k: string) => (seen[k] = (seen[k] ?? 0) + 1);
  // only the fields the list shows, since every record is in the page
  const items = getRecords().map((r) => {
    const rec = r.kind === "open question" || r.status !== "listed" ? getRecord(r.qid) : null;
    const statusKey = statusOf(r, rec?.history);
    return { qid: r.qid, kind: r.kind, library: r.library, first_seen: r.first_seen, events: r.events,
    title: plain(r.title), title_full: r.title_full ? plain(r.title_full) : undefined, statusKey,
    word: r.verdict === "duplicate" ? statusWord(statusKey, r.verdict) : undefined,
    title_by: r.title_by, paper_words: rec?.paper_words ? plain(rec.paper_words) : undefined,
    raised: r.kind === "open question" ? sourceYear(r.qid) : null }; })
    .map((i) => ({ i, rank: RANK[i.statusKey], n: RANK[i.statusKey] === 0 ? turn(i.statusKey) : 0 }))
    .sort((a, b) => a.rank - b.rank || a.n - b.n || TURN.indexOf(a.i.statusKey) - TURN.indexOf(b.i.statusKey))
    .map(({ i }) => i);
  return (
    <article className="doc">
      <div className="hero">
        <h1>Every question we track</h1>
        <p className="lede">Questions papers left open, findings that conflict and limits that keep coming back, all drawn from
          the papers in our libraries. Each has a permanent record you can follow or cite: its status in words, the papers
          behind it, and every change since it was first seen.</p>
        <p className="page-purpose small">To explore one field as a whole, with its map, open <Link prefetch={false} href="/library/">Libraries</Link>.</p>
      </div>
      <QuestionsClient items={items} libs={libs}
                       statuses={Object.fromEntries(Object.entries(STATUS).map(([k, v]) => [k, k === "set-aside" ? "Set aside" : v.word]))} />
    </article>
  );
}

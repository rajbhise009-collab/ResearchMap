import "../components/pages.css";
import "../components/launch.css";
import Link from "next/link";
import type { Metadata } from "next";
import { getLibraries } from "../../lib/data";
import { getRecords, plain, statusOf, STATUS } from "../../lib/records";
import { pageMeta } from "../../lib/meta";
import { sourceYear } from "../../lib/survey";
import QuestionsClient from "./QuestionsClient";

export const metadata: Metadata = pageMeta({
  title: "Questions",
  description: "Every open question, disagreement and limitation ResearchMap tracks, each with a stable record, "
    + "a status in words and a dated history.",
  path: "/questions/",
});

export default function QuestionsPage() {
  const libs = getLibraries().libraries.map((l) => ({ slug: l.slug, name: l.name }));
  const items = getRecords().map((r) => ({ ...r, title: plain(r.title), title_full: r.title_full ? plain(r.title_full) : undefined, statusKey: statusOf(r),
    raised: r.kind === "open question" ? sourceYear(r.qid) : null }));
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
                       statuses={Object.fromEntries(Object.entries(STATUS).map(([k, v]) => [k, v.word]))} />
    </article>
  );
}

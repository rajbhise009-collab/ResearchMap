import "../components/pages.css";
import "../components/launch.css";
import Link from "next/link";
import type { Metadata } from "next";
import { getLibraries } from "../../lib/data";
import { getRecords, plain, statusOf, STATUS } from "../../lib/records";
import { pageMeta } from "../../lib/meta";
import QuestionsClient from "./QuestionsClient";

export const metadata: Metadata = pageMeta({
  title: "Questions",
  description: "Every open question, disagreement and limitation ResearchMap tracks, each with a stable record, "
    + "a status in words and a dated history.",
  path: "/questions/",
});

export default function QuestionsPage() {
  const libs = getLibraries().libraries.map((l) => ({ slug: l.slug, name: l.name }));
  const items = getRecords().map((r) => ({ ...r, title: plain(r.title), title_full: r.title_full ? plain(r.title_full) : undefined, statusKey: statusOf(r) }));
  return (
    <article className="doc">
      <div className="hero">
        <div className="eyebrow">Questions · across every library</div>
        <h1>Every question we track</h1>
        <p className="lede">One list of every open question, disagreement and limitation, from all libraries. Use it to
          filter, follow or cite a single question: each has a permanent record with its status in words, when it was
          first seen, and every change since, with the papers behind each change.</p>
        <p className="page-purpose small">To explore one field as a whole, with its map, open <Link prefetch={false} href="/library/">Libraries</Link>.</p>
      </div>
      <QuestionsClient items={items} libs={libs}
                       statuses={Object.fromEntries(Object.entries(STATUS).map(([k, v]) => [k, v.word]))} />
    </article>
  );
}

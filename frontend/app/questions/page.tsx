import "../components/pages.css";
import "../components/launch.css";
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
  const libs = getLibraries().libraries.map((l) => ({ slug: l.slug, name: l.short_name || l.name }));
  const items = getRecords().map((r) => ({ ...r, title: plain(r.title), title_full: r.title_full ? plain(r.title_full) : undefined, statusKey: statusOf(r) }));
  return (
    <article className="doc">
      <div className="hero">
        <div className="eyebrow">Questions</div>
        <h1>Every question we track</h1>
        <p className="lede">Each open question, disagreement and limitation the libraries have listed has a
          permanent record: its status in words, when it was first seen, and every change since, with the papers
          behind each change.</p>
      </div>
      <QuestionsClient items={items} libs={libs}
                       statuses={Object.fromEntries(Object.entries(STATUS).map(([k, v]) => [k, v.word]))}
                       shapes={Object.fromEntries(Object.entries(STATUS).map(([k, v]) => [k, v.shape]))} />
    </article>
  );
}

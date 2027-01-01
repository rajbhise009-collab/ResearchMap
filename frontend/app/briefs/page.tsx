import "../components/pages.css";
import "../components/launch.css";
import "./idea.css";
import Link from "next/link";
import type { Metadata } from "next";
import { getBriefs } from "../../lib/briefs";
import { getLibraries } from "../../lib/data";
import { pageMeta } from "../../lib/meta";
import { site } from "../../lib/site";
import IdeaCheck from "./IdeaCheck";
import RequestLink, { requestMailto } from "../components/RequestLink";

export const metadata: Metadata = pageMeta({
  title: "Check a research idea",
  description: "Describe a research idea and see matching open questions, disagreements between studies, recurring limits "
    + "and papers to read. Free, and it runs in your browser. Accuracy not yet measured.",
  path: "/briefs/",
});

export default function BriefsPage() {
  const briefs = getBriefs();
  const libraries = getLibraries().libraries;
  const form = (site.briefRequestUrl || "").trim();
  return (
    <article className="doc">
      <div className="hero">
        <h1>Check a research idea</h1>
        <p className="lede">See what papers here say near it: questions they left open, studies that disagree, limits that keep coming up, and what to read.</p>
      </div>
      <IdeaCheck />
      <p className="small">It covers only these {libraries.length} subjects: {libraries.map((l) => l.name).join("; ")}. Finding nothing does not mean nobody has studied it.</p>
      <p className="not-advice" role="note">
        <strong>Accuracy not yet measured.</strong> Nobody has yet checked how often a brief misses or misreads
        something. Use it as a reading list to check against the papers. <Link prefetch={false} href="/accuracy/">What has been measured</Link>.
      </p>
      <section className="block" aria-labelledby="samples">
        <h2 id="samples">Two sample briefs</h2>
        <p>A <em>brief</em> goes further: a short written report on one question, from one library. It lists what is still open, where studies
          disagree, what keeps going wrong, and who says what, with the papers behind every point. It is a check to run before writing a
          proposal, not a literature review.</p>
        <div className="ways-in">
          {briefs.map((b) => (
            <Link prefetch={false} key={b.slug} href={`/briefs/${b.slug}/`}>
              <strong>{b.question}</strong>
              <span>{b.library_name}: {b.n_results} results, {b.n_papers} papers</span>
            </Link>
          ))}
        </div>
      </section>
      <section className="block" aria-labelledby="ask">
        <h2 id="ask">Asking for a brief</h2>
        {form ? (
          <p><a className="cta" href={form}>Ask for a free brief</a></p>
        ) : (
          <p><strong>Free briefs are currently by invitation.</strong> To ask, write to{" "}
            <a href={requestMailto("briefs page")}>contact@research-map.com</a> with your question and the subject it
            belongs to.</p>
        )}
        <RequestLink context="briefs page" />
        <h3>Privacy</h3>
        <p className="small">
          Nothing on this page collects anything. The one exception is the email form under your results, and only if you fill it in: it
          sends your address to {site.updatesProvider || "us"}, never your idea. An email you send is read by the project&apos;s author only and is
          not shared. If a request form opens later, this note will say exactly what it asks for, who can see your
          answers and when they are deleted.
        </p>
      </section>
    </article>
  );
}

import "../components/pages.css";
import "../components/launch.css";
import Link from "next/link";
import type { Metadata } from "next";
import { getBriefs } from "../../lib/briefs";
import { pageMeta } from "../../lib/meta";
import { site } from "../../lib/site";
import RequestLink from "../components/RequestLink";

export const metadata: Metadata = pageMeta({
  title: "Briefs: a proposal check",
  description: "Before you commit to a research question: what one library already shows about it, where studies "
    + "disagree, and which questions are still open. Two samples. Accuracy not yet measured.",
  path: "/briefs/",
});

export default function BriefsPage() {
  const briefs = getBriefs();
  const form = (site.briefRequestUrl || "").trim();
  return (
    <article className="doc">
      <div className="hero">
        <div className="eyebrow">Proposal check</div>
        <h1>A proposal check, before you commit</h1>
        <p className="lede">
          You give us one research question you are thinking of working on. You get back a short written report,
          a <em>brief</em>, on what one library already shows about it, before you spend months on it. Where the
          library has them, a brief lists:
        </p>
        <ol className="brief-gets">
          <li><strong>What is still open.</strong> Questions papers raised that no later paper in the library took up.</li>
          <li><strong>Where studies disagree.</strong> Findings that appear to conflict, with the claim from each paper.</li>
          <li><strong>What keeps going wrong.</strong> Limits several teams ran into, so you can work around them.</li>
          <li><strong>Who says what, and what to read.</strong> An evidence matrix of papers against findings, and the
            papers behind every point.</li>
        </ol>
        <p className="small muted">It is a check to run before writing a proposal, not a literature review. Open a
          sample below to see exactly what one looks like.</p>
      </div>
      <p className="not-advice" role="note">
        <strong>Accuracy not yet measured.</strong> Nobody has yet checked how often a brief misses or misreads
        something. Use it as a reading list to check against the papers. <Link prefetch={false} href="/accuracy/">What has been measured</Link>.
      </p>
      <section className="block" aria-labelledby="samples">
        <h2 id="samples">Two sample briefs</h2>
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
            <a href="mailto:contact@research-map.com">contact@research-map.com</a> with your question and the subject it
            belongs to.</p>
        )}
        <RequestLink context="briefs page" />
        <h3>Privacy</h3>
        <p className="small">
          Nothing on this page collects anything. An email you send is read by the project&apos;s author only and is
          not shared. If a request form opens later, this note will say exactly what it asks for, who can see your
          answers and when they are deleted.
        </p>
      </section>
    </article>
  );
}

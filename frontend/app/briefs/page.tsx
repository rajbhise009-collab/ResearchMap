import "../components/pages.css";
import Link from "next/link";
import type { Metadata } from "next";
import { getBriefs } from "../../lib/briefs";
import { pageMeta } from "../../lib/meta";

export const metadata: Metadata = pageMeta({
  title: "Briefs",
  description: "Short reading lists on one question, drawn from one library's results. Accuracy not yet measured.",
  path: "/briefs/",
});

export default function BriefsPage() {
  const briefs = getBriefs();
  return (
    <article className="doc">
      <div className="hero">
        <div className="eyebrow">Briefs</div>
        <h1>A short brief on one question</h1>
        <p className="lede">
          A brief takes one question and pulls together what one library already shows about it: the
          disagreements, the open questions, the problems several teams ran into, and the papers behind them.
        </p>
      </div>
      <p className="not-advice" role="note">
        <strong>Accuracy not yet measured.</strong> Nobody has yet checked how often a brief misses or misreads
        something. Treat a brief as a reading list to check against the papers, not a review.
      </p>
      <section className="block">
        <h2>Sample briefs</h2>
        <ul>
          {briefs.map((b) => (
            <li key={b.slug}>
              <Link href={`/briefs/${b.slug}/`}>{b.question}</Link>{" "}
              <span className="small muted">({b.library_name}: {b.n_results} results, {b.n_papers} papers)</span>
            </li>
          ))}
        </ul>
      </section>
      <section className="block">
        <h2>Asking for a brief</h2>
        <p>Free briefs are currently by invitation.</p>
        <h3>Privacy</h3>
        <p className="small">
          Nothing on this page collects anything. If a way to ask for a brief opens later, this note will say
          exactly what it asks for, who can see your answers and when they are deleted.
        </p>
      </section>
    </article>
  );
}

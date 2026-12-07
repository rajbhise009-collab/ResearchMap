import "../components/pages.css";
import Link from "next/link";
import type { Metadata } from "next";
import { getBriefs } from "../../lib/briefs";
import { site } from "../../lib/site";
import { pageMeta } from "../../lib/meta";

export const metadata: Metadata = pageMeta({
  title: "Briefs",
  description: "Short reading lists on one question, drawn from one library's results. Accuracy not yet measured.",
  path: "/briefs/",
});

/** The request form's address (site.config.json briefRequestUrl). Until a
 *  real https address is set, the button is shown but not a link. */
const FORM = site.briefRequestUrl || "<FORM URL>";
const FORM_LIVE = /^https:\/\//.test(FORM);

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
        <h2>Ask for a brief</h2>
        <p>Have a question one of the libraries might help with? Ask for a brief on it.</p>
        {FORM_LIVE ? (
          <p><a className="btn" href={FORM} rel="noopener">Request a free brief</a></p>
        ) : (
          <p>
            <button type="button" className="btn" disabled aria-describedby="form-soon">Request a free brief</button>{" "}
            <span id="form-soon" className="small muted">The request form is not open yet.</span>
          </p>
        )}
        <h3>Privacy</h3>
        <p className="small">
          Nothing on this page collects anything. The request form is a separate page; when it opens, this note
          will say exactly what it asks for, who can see your answers and when they are deleted. Your question is
          used only to make your brief.
        </p>
      </section>
    </article>
  );
}

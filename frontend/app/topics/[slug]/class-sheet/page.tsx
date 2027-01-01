// One page to print for a class: the question, each side in the papers' own words, links to the papers, four questions.
// Everything comes from the topic page's own text (lib/topics.ts). Not listed for search engines: the topic page is.
import "../../../components/pages.css";
import "../../../components/launch.css";
import "../../topics.css";
import Link from "next/link";
import type { Metadata } from "next";
import { getLibraries } from "../../../../lib/data";
import { paperInfo } from "../../../../lib/survey";
import { longDate } from "../../../../lib/records";
import { pageMeta } from "../../../../lib/meta";
import { absUrl } from "../../../../lib/site";
import { TOPICS } from "../../../../lib/topics";
import PrintButton from "../../../components/PrintButton";

/** Papers shown for each side; the topic page has them all. */
const SHOWN = 2;
const short = (path: string) => absUrl(path).replace(/^https:\/\//, "");

export function generateStaticParams() {
  return TOPICS.map((t) => ({ slug: t.slug }));
}

export async function generateMetadata(props: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const { slug } = await props.params, t = TOPICS.find((x) => x.slug === slug)!;
  return { ...pageMeta({ title: `Class sheet: ${t.question}`, description: `One page to print: ${t.question} Each side in the papers’ own words, links to the papers, and four questions to discuss.`,
    path: `/topics/${slug}/class-sheet/`, image: `/og/topics/${slug}.jpg`, ownWords: true }), robots: { index: false, follow: true } };
}

export default async function ClassSheet(props: { params: Promise<{ slug: string }> }) {
  const { slug } = await props.params, t = TOPICS.find((x) => x.slug === slug)!;
  const lib = getLibraries().libraries.find((l) => l.slug === t.library)!;
  return (
    <article className="rec topic class-sheet">
      <h1 className="rec-title">{t.question}</h1>
      <p className="small muted">A class sheet from ResearchMap. Research preview, not yet validated.{lib.not_advice_note ? " Not medical advice." : ""} Updated {longDate(t.updated)}.</p>
      <div className="cite-actions sheet-do"><PrintButton label="Print this sheet" /> <Link prefetch={false} className="cite-btn" href={`/topics/${slug}/`}>Back to the topic page</Link></div>
      <h2>In short</h2>
      <p>{t.answer}</p>
      <h2>What the papers say, in their own words</h2>
      <div className="sheet-sides">
        {t.sides.map((s) => (
          <section key={s.says}>
            <h3>{s.says}</h3>
            {s.papers.slice(0, SHOWN).map((p) => {
              const info = paperInfo(lib, p.wid);
              return (
                <figure key={p.wid}>
                  <blockquote data-from-paper="">“{p.quote}”</blockquote>
                  <figcaption>{info.title}{info.year ? ` (${info.year})` : ""}. <Link prefetch={false} className="sheet-url" href={`/paper/${p.wid}/`}>{short(`/paper/${p.wid}/`)}</Link></figcaption>
                </figure>
              );
            })}
          </section>
        ))}
      </div>
      <h2>Discuss</h2>
      <ol>{t.discuss.map((q) => <li key={q}>{q}</li>)}</ol>
      <p className="small muted">Every paper we quote, why they may differ and what is still unknown: <Link prefetch={false} className="sheet-url" href={`/topics/${slug}/`}>{short(`/topics/${slug}/`)}</Link>.
        Written with AI from the papers, mostly from their abstracts, and checked by AI, not by a person.</p>
    </article>
  );
}

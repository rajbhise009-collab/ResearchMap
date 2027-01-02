import "../../components/pages.css";
import "../../components/launch.css";
import "../topics.css";
import Link from "next/link";
import type { Metadata } from "next";
import { getLibraries } from "../../../lib/data";
import { paperInfo } from "../../../lib/survey";
import { getRecord, longDate, plain, statusOf } from "../../../lib/records";
import { openingSentences, pageMeta, TITLE_MAX } from "../../../lib/meta";
import { absUrl, site, SITE_URL } from "../../../lib/site";
import { TOPICS } from "../../../lib/topics";
import { HowToCite } from "../../components/CiteExport";
import CopyLink from "../../components/CopyLink";
import { SectionCrumbsLd } from "../../components/CrumbsLd";
import JsonLd from "../../components/JsonLd";
import LibraryNote from "../../components/LibraryNote";
import Linked from "../../components/Linked";
import RecordLinks from "../../components/RecordLinks";
import SendThis from "../../components/SendThis";
import FirstStep from "../../components/FirstStep";
import NextThree, { IDEA_STEP } from "../../components/NextThree";
import UpdatesLine from "../../components/UpdatesLine";

export function generateStaticParams() {
  return TOPICS.map((t) => ({ slug: t.slug }));
}

const topic = (slug: string) => TOPICS.find((t) => t.slug === slug)!;

export async function generateMetadata(props: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const t = topic((await props.params).slug);
  const what = " What studies found";
  return pageMeta({ title: t.question + (t.question.length + what.length <= TITLE_MAX ? what : ""), whole: true, shareTitle: t.question, description: openingSentences(t.answer), path: `/topics/${t.slug}/`, librarySlug: t.library, image: `/og/topics/${t.slug}.jpg` });
}

export default async function TopicPage(props: { params: Promise<{ slug: string }> }) {
  const t = topic((await props.params).slug);
  const lib = getLibraries().libraries.find((l) => l.slug === t.library)!;
  const records = t.records.map((q) => getRecord(q)).map((r) => ({ qid: r.qid, title: r.title, titleFull: r.title_full, kind: r.kind, status: statusOf(r, r.history), since: [r.label?.since, ...r.history.filter((h) => h.event === "audited").map((h) => h.date)].filter(Boolean).sort().pop() }));
  const changed = records.filter((r) => r.kind === "disagreement" && r.status !== "real").length;
  const checked = records.map((r) => r.since).filter((d): d is string => !!d).sort().pop();
  const lead = records.find((r) => r.status === "real") ?? records.find((r) => r.status === "open") ?? records[0];
  const all = getLibraries().libraries;
  const also = (t.also ?? []).map((x) => {
    if (!("wid" in x)) return { ...x, held: false };
    const info = [lib, ...all].map((l) => paperInfo(l, x.wid)).find((p) => p.title !== x.wid)!;
    return { says: x.says, title: info.title, year: info.year, url: `/paper/${x.wid}/`, held: true };
  });
  const at = TOPICS.indexOf(t), others = [...TOPICS.slice(at + 1), ...TOPICS.slice(0, at)];
  const next = others.find((x) => x.library === t.library) ?? others[0];
  return (
    <article className="rec topic">
      <SectionCrumbsLd section="topics" heading={t.question} path={`/topics/${t.slug}/`} />
      <JsonLd data={{ "@context": "https://schema.org", "@type": "Article", headline: t.question, description: t.answer, url: absUrl(`/topics/${t.slug}/`),
        datePublished: t.published, dateModified: t.updated, inLanguage: "en", publisher: { "@type": "Organization", "@id": `${SITE_URL}/#organization`, name: site.siteName } }} />
      <h1 className="rec-title">{t.question}</h1>
      <section className="block" aria-labelledby="short">
        <h2 id="short">The short answer</h2>
        <p className="small muted">Our summary</p>
        <p className="topic-answer">{t.answer}</p>
        <p className="small muted">Updated <time dateTime={t.updated}>{longDate(t.updated)}</time>. Published <time dateTime={t.published}>{longDate(t.published)}</time>.</p>
        <LibraryNote note={lib.not_advice_note} />
        <SendThis path={`/topics/${t.slug}/`} title={t.question} />
      </section>
      {lead && <FirstStep says="ResearchMap sets out what studies found on a question, where they disagree and what is unknown."
                          kind={lead.status === "real" ? "A disagreement behind this page" : "A record behind this page"} title={plain(lead.title)}
                          go={lead.status === "real" ? "See both sides" : "See the record"} href={`/q/${lead.qid}/`} />}

      <section className="block" aria-labelledby="numbers">
        <h2 id="numbers">Key numbers</h2>
        <p className="small muted">Each figure is copied from the paper’s abstract. The words beside it are ours.</p>
        <ul className="topic-numbers">{t.numbers.map((n) => {
          const info = paperInfo(lib, n.wid);
          return (
            <li key={n.wid + n.value}><strong data-number={n.wid}>{n.value}</strong>
              <p><Linked text={n.what} /> <span className="small muted">Source: <Link prefetch={false} className="lit" href={`/paper/${n.wid}/`}>{info.title}</Link>{info.year ? ` (${info.year})` : ""}</span></p></li>
          );
        })}</ul>
      </section>

      <section className="block" aria-labelledby="sides">
        <h2 id="sides">What the studies found</h2>
        <p className="small muted">The quotes are the papers’ own words, taken from their abstracts. In our summary, large trials and reviews count for more than small or weak studies.</p>
        <div className="topic-sides">
          {t.sides.map((s) => (
            <div key={s.says}>
              <h3>{s.says}</h3>
              {s.papers.map((p) => {
                const info = paperInfo(lib, p.wid);
                return (
                  <figure key={p.wid} className="topic-quote">
                    <blockquote data-from-paper="">“{p.quote}”</blockquote>
                    <figcaption className="small"><Link prefetch={false} className="lit" href={`/paper/${p.wid}/`}>{info.title}</Link>
                      <span className="muted">{info.year ? ` (${info.year})` : ""}</span></figcaption>
                  </figure>
                );
              })}
            </div>
          ))}
        </div>
      </section>

      {also.length > 0 && <section className="block" aria-labelledby="also">
        <h2 id="also">Other studies to know</h2>
        <p className="small muted">We do not quote these. Each line gives the main result in our words, from the study’s public summary.</p>
        <ul>{also.map((x) => (
          <li key={x.url}>{x.says} <span className="small muted">Source: {x.held ? <Link prefetch={false} className="lit" href={x.url}>{x.title}</Link> : <a className="lit" href={x.url}>{x.title}</a>}{x.year ? ` (${x.year})` : ""}.{x.held ? "" : " Not in our library."}</span></li>
        ))}</ul>
      </section>}

      <section className="block" aria-labelledby="differ">
        <h2 id="differ">Why they may differ</h2>
        <p className="small muted">Our summary</p>
        <ul>{t.differ.map((x) => <li key={x}><Linked text={x} /></li>)}</ul>
      </section>

      <section className="block" aria-labelledby="unknown">
        <h2 id="unknown">What is still unknown</h2>
        <p className="small muted">Our summary</p>
        <ul>{t.unknown.map((x) => <li key={x}><Linked text={x} /></li>)}</ul>
      </section>

      <section className="block" aria-labelledby="asked">
        <h2 id="asked">Related questions</h2>
        <p className="small muted">Answered by us, from the papers on this page.</p>
        {t.asked.map((x) => <div key={x.q} className="topic-asked"><h3>{x.q}</h3><p><Linked text={x.a} /></p></div>)}
      </section>

      <section className="block" aria-labelledby="records">
        <h2 id="records">The records behind this page</h2>
        {changed > 0 && <p className="note-card small"><strong>Something has changed.</strong> {changed} of these {records.length} records
          no longer stands as a disagreement. The status beside each one is current; the summary above may be older.</p>}
        <p className="small">A disagreement compares two papers. An open question or a limit is something the papers themselves raise. Each record keeps its own history. Some of the papers quoted above come from the wider library, not from these records. The disagreements were checked by AI{checked ? `, most recently on ${longDate(checked)}` : ""}, not by a person.</p>
        <RecordLinks items={records} />
        <p className="small">These papers come from the <Link prefetch={false} href={`/library/${lib.slug}/`}>{lib.name} library</Link> ({lib.n_papers} papers).
          It does not hold every study on the question. This page was written with AI from the papers named here, mostly from their abstracts. It is a research preview.
          Found a mistake? <Link prefetch={false} href="/contact/">Tell us</Link>.</p>
      </section>
      <section className="block" aria-labelledby="use">
        <h2 id="use">Use this page</h2>
        <p>For a class, a talk or a post. The class sheet is one printed page: the question, each side, links to the papers and four questions to discuss.</p>
        <div className="cite-actions">
          <Link prefetch={false} className="cite-btn" href={`/topics/${t.slug}/class-sheet/`}>Open the class sheet</Link>
          <a className="cite-btn" data-act="exported" href={`/og/topics/${t.slug}.jpg`} download={`researchmap-${t.slug}.jpg`}>Download the image</a>
          <CopyLink path={`/topics/${t.slug}/`} label="Copy link" />
        </div>
      </section>
      <section className="block" aria-labelledby="cite">
        <h2 id="cite">Cite this page</h2>
        <HowToCite open pageName={t.question} note={`Updated ${longDate(t.updated)}. To support a finding, cite the papers, not this page.`} />
      </section>
      <UpdatesLine />
      <NextThree steps={[
        ...(next ? [{ href: `/topics/${next.slug}/`, title: next.question, note: "Another question, with both sides quoted." }] : []),
        { href: `/library/${lib.slug}/`, title: `The ${lib.name} library`, note: `A map of ${lib.n_papers} papers and what they leave open.` },
        IDEA_STEP,
      ]} />
    </article>
  );
}

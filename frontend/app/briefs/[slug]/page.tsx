import "../../components/pages.css";
import "../../components/launch.css";
import PrintButton from "../../components/PrintButton";
import { recordForResult, getRecord, statusOf } from "../../../lib/records";
import StatusLine from "../../components/StatusLine";
import TitleSource from "../../components/TitleSource";
import { Glyph } from "../../components/Glyph";
import Link from "next/link";
import CopyLink from "../../components/CopyLink";
import type { Metadata } from "next";
import { getBrief, getBriefs, getLibraryMatrix } from "../../../lib/briefs";
import EvidenceMatrix, { restrict, type MatrixData } from "../../components/EvidenceMatrix";
import { pageMeta, clip } from "../../../lib/meta";

export function generateStaticParams() {
  return getBriefs().map((b) => ({ slug: b.slug }));
}

export async function generateMetadata(props: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const params = await props.params;
  const b = getBrief(params.slug);
  return pageMeta({
    title: clip(b.question, 90),
    description: clip(`A sample brief from the ${b.library_name} library: ${b.results.length} results and ` +
      `${b.papers.length} papers. Accuracy not yet measured.`, 158),
    path: `/briefs/${b.slug}/`,
    librarySlug: b.library,
  });
}

const SECTIONS: Array<[string, string]> = [
  ["disagreement", "Disagreements"],
  ["unfollowed_future_work", "Open questions: no later paper in the library took them up"],
  ["unaddressed_limitation", "Recurring limits: problems several teams ran into"],
  ["method_transfer", "Methods that might transfer: not yet verified"],
];

export default async function BriefPage(props: { params: Promise<{ slug: string }> }) {
  const params = await props.params;
  const b = getBrief(params.slug);
  const lib = `?lib=${encodeURIComponent(b.library)}`;
  return (
    <article className="doc">
      <div className="hero">
        <div className="eyebrow"><Link prefetch={false} href="/briefs/">Briefs</Link> · Proposal check (sample) · {b.library_name}</div>
        <h1>{b.question}</h1>
        <p className="lede">
          Drawn from the {b.library_name} library ({b.library_papers} papers). It only knows the papers in
          that library.
        </p>
        <p><PrintButton label="Print as a brief" /></p>
      </div>
      {b.not_advice_note && (
        <p className="not-advice" role="note"><strong>Note:</strong> {b.not_advice_note}</p>
      )}
      <p className="not-advice" role="note"><strong>{`${b.accuracy.split(".")[0]}.`}</strong>{" "}
        {b.accuracy.split(".").slice(1).join(".").trim()}</p>
      {SECTIONS.map(([k, title]) => {
        const rs = b.results.filter((r) => r.kind_id === k);
        if (!rs.length) return null;
        return (
          <section className="block" key={k}>
            <h2>{title}</h2>
            <ul className="brief-results">
              {rs.map((r) => {
                const qid = recordForResult(r.slug);
                return (
                <li key={r.slug}>
                  <p className="brief-status">
                    {qid ? <StatusLine status={statusOf(getRecord(qid), getRecord(qid).history)} />
                      : k === "method_transfer" ? <span className="status"><Glyph shape="bridge" /><span>Method that might transfer</span></span> : null}
                    {k === "unfollowed_future_work" && <span className="small muted"> Future-work item, as extracted</span>}
                  </p>
                  <Link prefetch={false} className={k === "unfollowed_future_work" && !r.title_by ? "lit lit-md" : "brief-headline"} href={`/gap/${r.slug}/${lib}`} title={r.headline_full}>{r.headline}</Link>
                  <TitleSource by={r.title_by} words={r.paper_words} />
                  <p className="brief-meta small">
                    {r.papers.length > 0 && (
                      <span>Papers: {r.papers.map((w, j) => (
                        <span key={w}>{j ? ", " : ""}<Link prefetch={false} href={`/paper/${w}/`}>{w}</Link></span>))}</span>
                    )}
                    {recordForResult(r.slug) && (
                      <span><Link prefetch={false} href={`/q/${recordForResult(r.slug)}/`}>the claims and sentences behind it</Link></span>
                    )}
                    <span className="brief-share"><CopyLink path={`/gap/${r.slug}/`} /></span>
                  </p>
                </li>
                );
              })}
            </ul>
          </section>
        );
      })}
      <section className="block">
        <h2>Evidence matrix</h2>
        <EvidenceMatrix m={restrict(getLibraryMatrix(b.library) as MatrixData, b.results.map((r) => r.slug))}
                        caption="Papers against this brief's findings" libQuery={lib} />
      </section>
      <section className="block">
        <h2>The papers behind these results</h2>
        <ul className="small">
          {b.papers.map((p) => (
            <li key={p.wid}>
              <Link prefetch={false} href={`/paper/${p.wid}/`}>{p.title || p.wid}</Link>
              {p.year ? ` (${p.year})` : ""} · read from the {p.read_from}
            </li>
          ))}
        </ul>
        {b.other_matching_papers > 0 && (
          <p className="small muted">
            {b.other_matching_papers} more paper{b.other_matching_papers === 1 ? "" : "s"} in the library{" "}
            {b.other_matching_papers === 1 ? "has" : "have"} a title on this topic but no listed result.{" "}
            <Link prefetch={false} href={`/papers/${lib}`}>Browse the papers</Link>.
          </p>
        )}
      </section>
      <section className="block">
        <h2>How this brief was made</h2>
        <p className="small">{b.method}</p>
      </section>
    </article>
  );
}

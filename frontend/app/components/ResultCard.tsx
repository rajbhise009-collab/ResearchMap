"use client";
// One result, in the reader's language. Progressive disclosure: the
// headline says what it is, one paragraph says why it surfaced, the
// caveats are always visible, and the evidence is one click away.

import { doiUrl, bareDoi } from "../../lib/doi";
import { authorLine } from "../../lib/authors";
import { cleanTitle } from "../../lib/text";
import Link from "next/link";
import type { GapDoc, PaperDoc } from "../../lib/types";
import { Strength, Caveats, Tag } from "./plain";
import { DevKV } from "./DevMode";
import { useRecordFor } from "../../lib/recordMap";
import StatusLine from "./StatusLine";
import { Glyph } from "./Glyph";
import { STATUS, statusForResult } from "../../lib/status";
import TitleSource from "./TitleSource";
import { LabelBadge } from "./LabelBadge";

export function GapResult({ gap, readMore }: { gap: GapDoc; readMore: string }) {
  const c = gap.consumer;
  const weak = c.strength === "Unverified lead";
  const href = `/gap/${gap.slug}/`;
  const qid = useRecordFor(href);
  const status = statusForResult(c.kind_id, c.verdict, c.headline);
  return (
    <article className={weak ? "result is-weak" : "result"}>
      <div className="result-head">
        {status ? <StatusLine status={status} />
          : c.kind_id === "method_transfer" ? <span className="status"><Glyph shape="bridge" /><span>Method that might transfer</span></span>
          : <span>{c.kind}</span>}
        {(status || c.kind_id === "method_transfer") && <span className="sr-only">{c.kind}</span>}
        <span className="sep" aria-hidden>·</span>
        <Strength label={c.strength} />
        <span className="sep" aria-hidden>·</span>
        <LabelBadge slug={gap.slug} />
      </div>

      <h3>
        <Link prefetch={false} href={href} className={c.headline_is_quoted ? "quoted" : undefined} title={c.headline_full}>
          {c.headline}
        </Link>
      </h3>

      <TitleSource by={c.title_by} words={c.paper_words} />

      {/* Caveats first: directly under the quote, before anything that
          explains or vouches for the result. Same full-size panels. */}
      <Caveats items={c.caveats} />

      {c.verdict_label && c.verdict_label !== (status && STATUS[status].word) && (
        <p className="verdict-chip small sans"
           data-verdict={c.verdict || "unaudited"}>
          {c.verdict_label}
        </p>
      )}

      <p className="why">{c.why}</p>

      <div className="result-foot">
        <Link prefetch={false} href={href} className="read-more">
          {readMore}
        </Link>
        <span>
          {c.paper_count} {c.paper_count === 1 ? "paper" : "papers"} behind this
        </span>
        {qid && (
          <Link prefetch={false} href={`/q/${qid}/`} className="small">Question record {qid}: its history</Link>
        )}
      </div>

      <DevKV title="Raw values" data={gap.dev} />
    </article>
  );
}

export function PaperResult({ paper, fidelityLabel, fidelityNote }: {
  paper: PaperDoc;
  fidelityLabel: string;
  fidelityNote: string;
}) {
  return (
    <article className="result paper-result">
      <h3><Link prefetch={false} href={`/paper/${paper.wid}/`}>{cleanTitle(paper.title) || paper.wid}</Link></h3>
      <div className="result-head">
        <span>Paper</span>
        {paper.year && (<><span className="sep" aria-hidden>·</span><span>{paper.year}</span></>)}
        {paper.venue && (<><span className="sep" aria-hidden>·</span><span>{paper.venue}</span></>)}
        {paper.abstract_only
          ? <Tag warn title={fidelityNote}>{fidelityLabel}</Tag>
          : <span className="chip chip-fid">Full text read</span>}
      </div>
      {authorLine(paper.authors, paper.n_authors) && (
        <p className="small paper-authors">{authorLine(paper.authors, paper.n_authors)}</p>
      )}
      {paper.excerpt && (
        <p className="small paper-excerpt"><span className="sr-only">From the abstract: </span>{paper.excerpt}</p>
      )}
      {(doiUrl(paper.doi) || paper.is_oa) && (
        <p className="small muted paper-doi">
          {doiUrl(paper.doi) && <a href={doiUrl(paper.doi) ?? undefined} target="_blank" rel="noopener noreferrer">doi:{bareDoi(paper.doi)}</a>}
          {doiUrl(paper.doi) && paper.is_oa && <span className="sep" aria-hidden> · </span>}
          {paper.is_oa && <span title="From OpenAlex: a free copy exists online. It is not what ResearchMap read.">Free to read</span>}
        </p>
      )}
      <DevKV title="Raw values" data={paper.dev} />
    </article>
  );
}

"use client";
import { cleanTitle } from "../../../lib/text";
// Library-aware client wrapper for paper detail. Reads the active
// library, fetches paper/{wid}.json from that library's snapshot; if
// missing, shows a NotInLibrary fallback naming which other libraries
// may contain this wid.

import type { ReactNode } from "react";
import Link from "next/link";
import { Tag, Caveat } from "../../components/plain";
import { LabelBadgeView } from "../../components/LabelBadge";
import { FALLBACK as LABELS } from "../../../lib/labels";
import { plain } from "../../../lib/plainIds";
import { DevKV, DevJSON } from "../../components/DevMode";
import GapSidebar from "../../gap/[slug]/GapSidebar";
import LibraryNote from "../../components/LibraryNote";
import { useLibraryData, LibrarySwitchNotice, type InitialLibraryData } from "../../components/useLibraryData";
import NotFoundBody from "../../components/NotFoundBody";
import { site } from "../../../lib/site";
import { PaperExport } from "../../components/CiteExport";
import { useLang } from "../../../lib/lang";
import type { PaperDetail } from "../../../lib/types";
import { bareDoi, doiUrl, recordedDoi } from "../../../lib/doi";
import { LoadingCards, LoadError } from "../../components/States";
import ReportedPanel from "../../components/ReportedPanel";
import SaveButton from "../../components/SaveButton";
import { nearestSentence } from "../../../lib/nearest";
import { authorLineLong, OA_NOTE } from "../../../lib/authors";

const wid = (pid: string) => pid.split(":").pop() as string;

export default function PaperDetailClient({ wid: routeWid, owners, initial, questions = null, first = null, tail = null }: {
  wid: string;
  owners: string[];
  initial?: InitialLibraryData<PaperDetail> | null;
  /** the question records this paper is part of, made on the server */
  questions?: ReactNode;
  /** under the title: what this site shows, and one thing to open; and where to go at the end of the page */
  first?: ReactNode;
  tail?: ReactNode;
}) {
  const lang = useLang();
  const res = useLibraryData<PaperDetail>(`paper/${routeWid}.json`, owners, initial);

  if (res.state === "loading") {
    return <LoadingCards label="Loading the paper…" detail />;
  }
  if (res.state === "missing") {
    return (
      <NotFoundBody what="paper" libraries={res.manifest.libraries} />
    );
  }
  if (res.state === "error") {
    return <LoadError what="this paper" />;
  }

  const p = res.data;
  const c = p.consumer;
  const ownLimits = p.limitations.filter((l) => l.source_scope === "own_work");
  const priorLimits = p.limitations.filter((l) => l.source_scope !== "own_work");
  const librarySlug = res.library.slug;
  const librarySuffix = `?lib=${encodeURIComponent(librarySlug)}`;

  const venue: string | null = (p as any).venue ?? null;
  const asExtracted = (
    <p className="small muted as-extracted">As extracted from the paper by a language model: close to its words, not verbatim.</p>
  );

  const sections: [string, string][] = [
    ...(questions ? [["questions", "Questions"] as [string, string]] : []),
    ["reported", "What this paper reports"],
    ...(p.abstract ? [["summary", "Summary"] as [string, string]] : []),
    ["claims", c.claims_label],
    ["limitations", c.limitations_label],
    ["future", c.future_work_label],
    ["methods", c.methods_label],
    ...((p.cites.length || p.cited_by.length)
        ? [["citations", c.citations_label] as [string, string]] : []),
  ];

  return (
    <div className="detail-grid">
      <div>
        <div className="detail-top">
          <Link prefetch={false} href={`/papers/${librarySuffix}`} className="crumb">
            {lang.ui.all_papers}
          </Link>
          {res.autoSwitched && <LibrarySwitchNotice library={res.library} />}
        </div>
        <header className="detail-head">
          <div className="result-head">
            <span>Paper</span>
            {p.year && (<><span className="sep" aria-hidden>·</span><span className="tnum">{p.year}</span></>)}
            {p.abstract_only
              ? <Tag warn>{lang.abstract_only.label}</Tag>
              : <Tag>{lang.full_text.label}</Tag>}
            <span className="sep" aria-hidden>·</span>
            <span className="small muted">{res.library.name}</span>
          </div>
          <h1 className="lit-title"><span data-from-paper="">{cleanTitle(p.title) || p.wid}</span></h1>
          {first}
          {authorLineLong(p.authors, p.n_authors) && (
            <p className="byline">{authorLineLong(p.authors, p.n_authors)}</p>
          )}
          {(venue || bareDoi(p.doi)) && (
            <p className="subtitle">
              {venue}{venue && bareDoi(p.doi) ? " · " : ""}
              {bareDoi(p.doi) && (
                <a href={doiUrl(p.doi) ?? undefined} target="_blank" rel="noopener noreferrer">
                  doi:{bareDoi(p.doi)}
                </a>
              )}
            </p>
          )}
          <p className="detail-actions"><SaveButton type="paper" id={p.wid} title={cleanTitle(p.title) || p.wid} lib={librarySlug} /></p>
          <dl className="ids" aria-label="Identifiers">
            <div><dt>OpenAlex</dt><dd className="mono"><a href={`https://openalex.org/${p.wid}`} target="_blank" rel="noopener noreferrer">{p.wid}</a></dd></div>
            <div><dt>DOI</dt><dd className="mono">{bareDoi(p.doi) ?? (p.doi ? <>{recordedDoi(p.doi)} <span className="muted small">(recorded, but doi.org does not know it)</span></> : <span className="muted">none recorded</span>)}</dd></div>
            <div><dt>Text read</dt><dd>{p.abstract_only ? "Abstract only" : "Full text"}</dd></div>
            <div><dt>Free copy</dt><dd>
              {p.is_oa === true
                ? (p.oa_url && /^https?:\/\//i.test(p.oa_url)
                    ? <a href={p.oa_url} target="_blank" rel="noopener noreferrer" title={OA_NOTE}>Free to read</a>
                    : <span>Listed as free, but we found no working link</span>)
                : p.is_oa === false ? <span>None known</span> : <span className="muted">not recorded</span>}
              {p.is_oa != null && <span className="muted small"> (OpenAlex)</span>}
            </dd></div>
            <div><dt>Library</dt><dd>{res.library.name}</dd></div>
          </dl>
        </header>
        <LibraryNote note={res.library.not_advice_note} />

        {p.abstract_only && (
          <Caveat label={c.fidelity.label}>{c.fidelity.text}</Caveat>
        )}

        {questions}

        <ReportedPanel p={p} />

        {p.abstract && (
          <section id="summary" className="block">
            <h2>Summary</h2>
            <p className="small muted as-extracted">The paper&apos;s abstract, as the source supplies it.</p>
            <p className="lit lit-abstract" data-from-paper="">{plain(p.abstract)}</p>
          </section>
        )}

        <section id="claims" className="block">
          <h2>{c.claims_label}</h2>
          {p.claims.length > 0 && <p className="small"><LabelBadgeView name={LABELS.names[0]} definition={LABELS.definitions[0]} /> <span className="muted">Every finding listed here was
            read from the paper by a language model; none has been checked against it by a person.</span></p>}
          {asExtracted}
          {p.claims.length ? (
            <ul className="quote-list">
              {p.claims.map((x) => {
                const near = nearestSentence(x.text, p.abstract);
                return (
                  <li key={x.id}><span data-from-paper="">{plain(x.text)}</span>
                    <details className="src-passage">
                      <summary>{near ? "Nearest sentence in the abstract" : "No close sentence in the abstract"}</summary>
                      {near
                        ? <p><q className="lit" data-from-paper="">{plain(near.sentence)}</q><span className="muted small"> The nearest sentence by shared words ({near.shared}); claims do not yet record the exact sentence they came from.</span></p>
                        : <p className="muted small">{p.abstract_only ? "The claim may paraphrase several sentences." : "It was read from the full text, which is not republished here."} Claims do not yet record the exact sentence they came from.</p>}
                    </details>
                  </li>
                );
              })}
            </ul>
          ) : <p className="muted">{c.no_claims}</p>}
        </section>

        <section id="limitations" className="block">
          <h2>{c.limitations_label}</h2>
          {asExtracted}
          {ownLimits.length ? (
            <ul className="quote-list">
              {ownLimits.map((x) => <li key={x.id}><span data-from-paper="">{plain(x.text)}</span></li>)}
            </ul>
          ) : <p className="muted">{c.no_limitations}</p>}
          {priorLimits.length > 0 && (
            <>
              <p className="section-eyebrow" style={{ marginTop: "var(--s-6)" }}>
                And what they said didn&apos;t work in earlier research
              </p>
              <ul className="quote-list">
                {priorLimits.map((x) => <li key={x.id}><span data-from-paper="">{plain(x.text)}</span></li>)}
              </ul>
            </>
          )}
        </section>

        <section id="future" className="block">
          <h2>{c.future_work_label}</h2>
          {asExtracted}
          {p.future_work.length ? (
            <ul className="quote-list">
              {p.future_work.map((x) => <li key={x.id}><span data-from-paper="">{plain(x.text)}</span></li>)}
            </ul>
          ) : <p className="muted">{c.no_future_work}</p>}
        </section>

        <section id="methods" className="block">
          <h2>{c.methods_label}</h2>
          {asExtracted}
          {p.methodologies.length ? (
            <ul className="quote-list">
              {p.methodologies.map((m) => (
                <li key={m.id}>
                  <span data-from-paper=""><strong>{m.name}</strong>
                  {m.description && <><br />{m.description}</>}</span>
                </li>
              ))}
            </ul>
          ) : <p className="muted">{c.no_methods}</p>}
        </section>

        {(p.cites.length > 0 || p.cited_by.length > 0) && (
          <section id="citations" className="block">
            <h2>{c.citations_label}</h2>
            {p.cites.length > 0 && (
              <>
                <p className="section-eyebrow">This paper builds on</p>
                {p.cites.map((x) => (
                  <div className="paper-line" key={`c-${x.paper_id}`}>
                    <span className="t">
                      <Link prefetch={false} href={`/paper/${wid(x.paper_id)}/${librarySuffix}`}>
                        {x.title ?? wid(x.paper_id)}
                      </Link>
                    </span>
                  </div>
                ))}
              </>
            )}
            {p.cited_by.length > 0 && (
              <>
                <p className="section-eyebrow" style={{ marginTop: "var(--s-6)" }}>
                  Later papers here that build on it
                </p>
                {p.cited_by.map((x) => (
                  <div className="paper-line" key={`b-${x.paper_id}`}>
                    <span className="t">
                      <Link prefetch={false} href={`/paper/${wid(x.paper_id)}/${librarySuffix}`}>
                        {x.title ?? wid(x.paper_id)}
                      </Link>
                    </span>
                  </div>
                ))}
              </>
            )}
          </section>
        )}

        <PaperExport paper={{
          paper_id: p.paper_id, wid: p.wid, title: cleanTitle(p.title) || null,
          year: p.year, doi: p.doi,
          venue: (p as any).venue ?? null,
          authors: p.authors ?? undefined, n_authors: p.n_authors,
        }} />

        {tail}

        <DevKV title={lang.dev.provenance_heading} data={{
          paper_id: p.paper_id,
          input_source: p.input_source,
          abstract_only: p.abstract_only,
          domain_centrality: p.domain_centrality,
          provenance: p.provenance ?? "null",
          doi: p.doi ?? "null",
          library: res.library.slug,
          claims: p.claims.length,
          limitations_own: ownLimits.length,
          limitations_prior: priorLimits.length,
          future_work: p.future_work.length,
          methodologies: p.methodologies.length,
        }} />
        <DevJSON title={lang.dev.json_heading} data={p} />
      </div>

      <GapSidebar sections={sections} />
    </div>
  );
}

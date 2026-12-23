"use client";
import Link from "next/link";
import { DevKV } from "../components/DevMode";
import { useLibraryData } from "../components/useLibraryData";
import type { LibraryBundle } from "../../lib/libraryBundle";
import RequestLink from "../components/RequestLink";
import type { Stats, LanguagePack, SiteFactsLibrary } from "../../lib/types";
import { LoadingCards } from "../components/States";
import { longDate, shortDate } from "../components/StatusChange";
import { useEffect, type ReactNode } from "react";
import { KINDS, KIND_ORDER, KIND_OF_LANG, KIND_OF_SCORER } from "../../lib/kinds";
import { waitingPairs } from "../../lib/pairTitle";

interface OpportunitiesFile {
  total: number;
  items: Array<{ slug: string; consumer: { kind_id: string } }>;
}
interface FindingsFile { items: Array<{ slug: string; title: string }>; }
interface DatasetsFile { distinct_datasets: number; shared_datasets: number;
                         datasets: Array<{ name: string; papers: string[] }> }
// changes.json (backend/app/api/retirement.py): results and papers that
// left this library. Their pages stay live; they are listed here.
interface ChangesFile {
  since: string;
  items: Array<{ kind: "result" | "paper"; slug?: string; wid?: string; headline: string; headline_full?: string;
                 date: string; status: string; reason: string }>;
}

export default function LibraryPageClient({ lang, facts, initial, fixed = false, map, heroless = false }: {
  /** the library's full-size map (server-rendered), shown right after the heading */
  map?: ReactNode;
  /** the page renders its own heading, map and note above (the map page) */
  heroless?: boolean;
  lang: LanguagePack; facts: SiteFactsLibrary[];
  /** this library's data, read at build time (full content in the static HTML) */
  initial?: LibraryBundle;
  /** /library/<slug>/: always this library, whatever the reader chose elsewhere */
  fixed?: boolean;
}) {
  const init = <T,>(data: T | null | undefined) =>
    initial ? { data: data as T, library: initial.library, fixed } : null;
  const statsRes = useLibraryData<Stats>("stats.json", undefined, init(initial?.stats));
  const oppsRes = useLibraryData<OpportunitiesFile>("opportunities.json", undefined, init(initial?.opps));
  const findingsRes = useLibraryData<FindingsFile>("findings.json", undefined, init(initial?.findings));
  const changesRes = useLibraryData<ChangesFile>("changes.json", undefined, init(initial?.changes));
  const changes = changesRes.state === "ready" ? changesRes.data : null;
  const datasetsRes = useLibraryData<DatasetsFile>("datasets.json", undefined, init(initial?.datasets));
  const datasets = datasetsRes.state === "ready" ? datasetsRes.data : null;

  const stats = statsRes.state === "ready" ? statsRes.data : null;
  const opps = oppsRes.state === "ready" ? oppsRes.data.items : [];
  const findings = findingsRes.state === "ready" ? findingsRes.data.items : [];
  const library = statsRes.state === "ready" ? statsRes.library
                    : oppsRes.state === "ready" ? oppsRes.library : null;
  // The same address shows whichever library was chosen: give the tab its name (the built page's title is generic).
  useEffect(() => {
    if (!library || fixed) return;
    const t = `${library.name}: the library — ResearchMap`;
    if (document.title !== t) document.title = t;
  }, [library, fixed]);
  const suffix = library ? `?lib=${encodeURIComponent(library.slug)}` : "";
  const fact = library ? facts.find((x) => x.slug === library.slug) : undefined;

  const byKind = new Map<string, number>();
  for (const o of opps) {
    byKind.set(o.consumer.kind_id,
                (byKind.get(o.consumer.kind_id) || 0) + 1);
  }

  if (statsRes.state === "loading") {
    return <LoadingCards label="Loading library composition…" detail />;
  }

  return (
    <>
      {!heroless && (
      <div className="hero" style={{ marginBottom: "var(--s-7)" }}>
        <div className="eyebrow">The library · Composition and findings</div>
        <h1 style={{ fontSize: "clamp(1.9rem, 3.6vw, 2.6rem)" }}>
          {library?.name ?? "The library"}
        </h1>
        <p className="lede">
          What is in the {library?.name ?? "this"} library, what we could
          read of it, and what the tool found when it looked.
        </p>
        {library?.not_advice_note && (
          <p className="not-advice" role="note">
            <strong>Note:</strong> {library.not_advice_note}
          </p>
        )}
      </div>
      )}

      {map}

      {stats && (
        <section className="block">
          <h2>What it holds</h2>
          <p>
            {`It holds ${stats.papers} papers. ${heroless ? "" : `${library?.blurb ?? ""} `}`}We could read {stats.full_text} of them in full. For the other{" "}
            {stats.abstract_only} we had only the abstract, which says far less about what went
            wrong in a study, so we know less about those papers than about the ones read in full.
          </p>
          {datasets && datasets.distinct_datasets > 0 && (
            <p>
              {stats.papers} papers, {datasets.distinct_datasets} distinct datasets or cohorts named
              {datasets.shared_datasets > 0 ? `; ${datasets.shared_datasets} of them used by more than one paper` : ""}.
              {datasets.datasets.filter((d) => d.papers.length > 1).length > 0 && (
                <span className="small"> Shared: {datasets.datasets.filter((d) => d.papers.length > 1).slice(0, 6)
                  .map((d) => `${d.name} (${d.papers.length} papers)`).join("; ")}.</span>
              )}
            </p>
          )}
          {fact?.built && <p className="small muted">Library built {shortDate(fact.built)}.</p>}
          {!fixed && library && (
            <p className="small">
              <Link prefetch={false} href={`/library/${library.slug}/`}>This library&apos;s own page (a link that always opens it)</Link>
            </p>
          )}
          <p className="small">
            <Link prefetch={false} href={`/papers/${suffix}`}>Browse the papers</Link>{" "}
            · <Link prefetch={false} href={`/matrix/${suffix}`}>See the evidence matrix</Link>{" "}
            · <Link prefetch={false} href={`/questions/${suffix}`}>Its question records, with history</Link>
          </p>
        </section>
      )}

      <section className="block">
        <h2>What the tool found</h2>
        {KIND_ORDER.map((key) => {
          const k = KINDS[key];
          const langId = Object.keys(KIND_OF_LANG).find((id) => KIND_OF_LANG[id] === key) ?? "";
          const r = fact?.results.find((x) => KIND_OF_SCORER[x.type] === key);
          const n = r?.count ?? (byKind.get(langId) || 0);
          if (r && r.count === 0 && key === "real") {
            const waiting = waitingPairs(fact);
            if (waiting) return (
              <div className="empty" key={key}>
                <h3>{waiting.toLocaleString("en")} possible disagreement{waiting === 1 ? "" : "s"}, not checked yet.</h3>
                <p>A language model compared pairs of very similar claims from different papers in this library and flagged
                  {" "}{waiting === 1 ? "one that" : "these as pairs that"} may conflict. Nobody has checked {waiting === 1 ? "it" : "them"} yet, so
                  {" "}{waiting === 1 ? "it is not" : "none is"} counted as a disagreement.</p>
                <p className="small"><Link prefetch={false} href={`/questions/?lib=${library?.slug ?? ""}&status=unchecked`}>See the flagged pairs</Link></p>
              </div>
            );
            return (
              <div className="empty" key={key}>
                <h3>{lang.no_disagreements.headline}</h3>
                <p>{lang.no_disagreements.body}</p>
                {findings.length > 0 && (
                  <p className="small">
                    <Link prefetch={false} href={`/findings/${findings[0].slug}/`}>
                      {lang.no_disagreements.link_label}
                    </Link>
                  </p>
                )}
              </div>
            );
          }
          return (
            <div className="evidence-item" key={key}>
              <div className="src">
                <strong className="tnum" style={{
                  color: "var(--ink-strong)",
                  fontFamily: "var(--font-sans)",
                  fontSize: "var(--step-1)",
                }}>{r && r.count === null ? "\u2014" : n}</strong>
                <span>{k.many.toLowerCase()}</span>
              </div>
              <p style={{ margin: 0 }}>{k.blurb}</p>
              {r?.note && (
                <p className="small muted" style={{ marginTop: "var(--s-2)" }}>
                  {r.note.charAt(0).toUpperCase() + r.note.slice(1)}.
                </p>
              )}
              {n > 0 && (
                <p className="small" style={{ marginTop: "var(--s-3)" }}>
                  <Link prefetch={false} href={`/gaps/${suffix}`}>See them</Link>
                </p>
              )}
            </div>
          );
        })}
      </section>

      {changes && changes.items.length > 0 && (
        <section className="block changed-since">
          <h2>Changed since {longDate(changes.since)}</h2>
          <p className="small">
            Results and papers that left this library&apos;s lists. Each keeps its page, which says
            what changed, when and why.
          </p>
          <ul className="small">
            {changes.items.map((c) => (
              <li key={c.slug || c.wid}>
                <Link prefetch={false} href={c.kind === "result" ? `/gap/${c.slug}/` : `/paper/${c.wid}/`} title={c.headline_full}>{c.headline}</Link>
                {" — "}{longDate(c.date)}: {c.status}
              </li>
            ))}
          </ul>
        </section>
      )}

      <section className="block">
        <h2>{lang.ui.findings_heading}</h2>
        <p>{lang.ui.findings_intro}</p>
        {stats?.audit_doubts && stats.audit_doubts.length > 0 && (
          <div className="audit-doubts">
            <p className="small"><strong>{lang.ui.audit_doubts_heading}</strong></p>
            <ul className="small">
              {stats.audit_doubts.map((d, i) => <li key={i}>{d}</li>)}
            </ul>
          </div>
        )}
        {/* The working reports and the spending note are for the people
            building the tool: kept one click away, not deleted. */}
        <details className="tech-notes">
          <summary>Technical notes ({findings.length} reports)</summary>
          <p className="small muted sans">{lang.ui.findings_are_technical}</p>
          {lang.ui.budget_note && <p className="small muted">{lang.ui.budget_note}</p>}
          <ul className="tech-list">
            {findings.map((f) => (
              <li key={f.slug}><Link prefetch={false} href={`/findings/${f.slug}/`}>{f.title}</Link></li>
            ))}
          </ul>
        </details>
      </section>

      <section className="block">
        <h2>Ask for a library or a brief</h2>
        <p className="small">Name a topic or a question, and we will reply by email.</p>
        <RequestLink context={library ? `library page: ${library.name}` : "library page"} />
      </section>

      {stats && (
        <>
          <DevKV title={lang.dev.corpus_heading} data={{
            library: library?.slug ?? "",
            papers: stats.papers,
            full_text: stats.full_text,
            abstract_only: stats.abstract_only,
            core: stats.core,
            peripheral: stats.peripheral,
            relationships: stats.relationships,
            manifest_hash: stats.manifest_hash ?? "null",
            note: stats.note,
          }} />
          {stats.scorer_yields && <DevKV title="Per-scorer yields" data={stats.scorer_yields} />}
        </>
      )}
    </>
  );
}

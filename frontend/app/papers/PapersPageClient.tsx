"use client";
import Link from "next/link";
import type { LanguagePack, PaperSummary } from "../../lib/types";
import { DevKV } from "../components/DevMode";
import { useLibraryData, type InitialLibraryData } from "../components/useLibraryData";
import { doiUrl, bareDoi } from "../../lib/doi";
import { useState } from "react";
import { LoadingCards, LoadError } from "../components/States";

type PapersFile = { total: number; items: PaperSummary[] };

// `initial`: the default library's list, read at build time, so the page is
// complete without JavaScript. If the reader's library is another one, the
// list is swapped for it after the page loads.
export default function PapersPageClient({ lang, initial }: {
  lang: LanguagePack; initial?: InitialLibraryData<PapersFile> | null;
}) {
  const res = useLibraryData<PapersFile>("papers.json", undefined, initial);
  const [source, setSource] = useState("all");

  const papers = res.state === "ready" ? res.data.items : [];
  const shown = papers.filter(
    (p) => source === "all" ||
      (source === "full" ? !p.abstract_only : p.abstract_only)
  );
  const abstractOnly = papers.filter((p) => p.abstract_only).length;
  const libName = res.state === "ready" ? res.library.name : "this library";
  const librarySlug = res.state === "ready" ? res.library.slug : null;
  const suffix = librarySlug ? `?lib=${encodeURIComponent(librarySlug)}` : "";

  return (
    <>
      <div className="hero page-head">
        <div className="eyebrow">The library · Every paper</div>
        <h1>
          {lang.ui.all_papers}
        </h1>
        <p className="lede">
          {res.state === "ready" && (
            <>The {papers.length} papers in the <em>{libName}</em> library. For {abstractOnly} of them we only had the summary — those are marked, because we know less about them than the rest.</>
          )}
        </p>
      </div>

      {res.state === "ready" && res.library.not_advice_note && (
        <p className="not-advice" role="note"><strong>Note:</strong> {res.library.not_advice_note}</p>
      )}
      {res.state === "loading" && <LoadingCards label="Loading the paper list…" count={4} />}
      {res.state === "error" && <LoadError what="the paper list" />}
      {res.state === "ready" && (
        <div className="page-grid">
          <aside className="page-aside" aria-label="Filters">
          <div className="filters">
            <label>
              what we had
              <select value={source} onChange={(e) => setSource(e.target.value)}>
                <option value="all">everything</option>
                <option value="full">{lang.full_text.label}</option>
                <option value="abstract">{lang.abstract_only.label}</option>
              </select>
            </label>
            <span className="count">{shown.length} of {papers.length}</span>
          </div>
          </aside>
          <div className="page-main">
          {shown.map((p) => (
            <div className="paper-line" key={p.wid}>
              <span className="t">
                <Link href={`/paper/${p.wid}/${suffix}`}>{p.title}</Link>
              </span>
              <span className="chip chip-fid" title={p.abstract_only ? lang.abstract_only.text : lang.full_text.text}>
                {p.abstract_only ? "Summary only" : "Full text read"}</span>
              {p.year && <span className="y">{p.year}</span>}
              {p.venue && <span className="y">{p.venue}</span>}
              {doiUrl(p.doi) && (
                <a className="y" href={doiUrl(p.doi) ?? undefined} target="_blank" rel="noopener noreferrer">
                  doi:{bareDoi(p.doi)}</a>
              )}
              <DevKV title="" data={p as any} />
            </div>
          ))}
          </div>
        </div>
      )}
    </>
  );
}

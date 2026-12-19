"use client";
import { cleanTitle } from "../../lib/text";
import { authorLine, OA_NOTE } from "../../lib/authors";
import Link from "next/link";
import type { LanguagePack, PaperSummary } from "../../lib/types";
import { DevKV } from "../components/DevMode";
import { useLibraryData, type InitialLibraryData } from "../components/useLibraryData";
import { doiUrl, bareDoi } from "../../lib/doi";
import { useEffect, useMemo, useState } from "react";
import { LoadingCards, LoadError } from "../components/States";
import { Select, TextInput } from "../components/Controls";
import ExportButtons from "../components/ExportButtons";

type PapersFile = { total: number; items: PaperSummary[] };

// `initial`: the default library's list, read at build time, so the page is
// complete without JavaScript. If the reader's library is another one, the
// list is swapped for it after the page loads.
export default function PapersPageClient({ lang, initial }: {
  lang: LanguagePack; initial?: InitialLibraryData<PapersFile> | null;
}) {
  const res = useLibraryData<PapersFile>("papers.json", undefined, initial);
  // What we had (src) and the order (sort) are kept in the address (?src=full&sort=year-new), so a copied link shows
  // the same list. The words typed into "Find a title" are not: they stay in the page.
  const [source, setSource] = useState("all");
  const [sort, setSort] = useState("listed");
  const [find, setFind] = useState("");
  const [limit, setLimit] = useState(Infinity);          // the page is complete without JavaScript; long lists are cut after load
  useEffect(() => {
    const q = new URLSearchParams(window.location.search);
    const s = q.get("src"), o = q.get("sort");
    if (s === "full" || s === "abstract") setSource(s);
    if (o && ["title", "year-new", "year-old", "full-first"].includes(o)) setSort(o);
    setLimit(60);
  }, []);
  const remember = (key: string, value: string, dflt: string) => {
    try {
      const u = new URL(window.location.href);
      if (value === dflt) u.searchParams.delete(key); else u.searchParams.set(key, value);
      window.history.replaceState(window.history.state, "", u.pathname + u.search + u.hash);
    } catch { /* sandboxed */ }
  };

  const papers = res.state === "ready" ? res.data.items : [];
  const shown = useMemo(() => {
    const f = find.trim().toLowerCase();
    const out = papers.filter((p) =>
      (source === "all" || (source === "full" ? !p.abstract_only : p.abstract_only)) &&
      (!f || (p.title ?? "").toLowerCase().includes(f)));
    if (sort === "title") out.sort((a, b) => (a.title ?? "").localeCompare(b.title ?? ""));
    else if (sort === "year-new") out.sort((a, b) => (b.year ?? 0) - (a.year ?? 0));
    else if (sort === "year-old") out.sort((a, b) => (a.year ?? 9999) - (b.year ?? 9999));
    else if (sort === "full-first") out.sort((a, b) => Number(a.abstract_only) - Number(b.abstract_only));
    return out;
  }, [papers, source, sort, find]);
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
              What we had
              <Select value={source} onChange={(e) => { setSource(e.target.value); remember("src", e.target.value, "all"); }}>
                <option value="all">Everything</option>
                <option value="full">{lang.full_text.label}</option>
                <option value="abstract">{lang.abstract_only.label}</option>
              </Select>
            </label>
            <label>
              Sort
              <Select value={sort} onChange={(e) => { setSort(e.target.value); remember("sort", e.target.value, "listed"); }}>
                <option value="listed">As listed</option>
                <option value="title">title, A to Z</option>
                <option value="year-new">year, newest first</option>
                <option value="year-old">year, oldest first</option>
                <option value="full-first">full text first</option>
              </Select>
            </label>
            <label>
              Find a title
              <TextInput value={find} onChange={(e) => setFind(e.target.value)} placeholder="Words in a title" />
            </label>
            <span className="count">{shown.length} of {papers.length}</span>
            <ExportButtons name={`researchmap-papers-${librarySlug ?? "library"}`} rows={() => shown.map((p) => ({
              paper_id: p.wid, title: cleanTitle(p.title), authors: authorLine(p.authors, p.n_authors) ?? "",
              year: p.year ?? "", venue: p.venue ?? "", doi: p.doi ?? "",
              text_read: p.abstract_only ? "abstract only" : "full text",
              free_copy_openalex: p.is_oa == null ? "" : p.is_oa ? "yes" : "none known" }))} />
          </div>
          </aside>
          <div className="page-main">
          {shown.length === 0 && <p role="status" className="muted">No paper in this list matches. Clear the filter or the words above.</p>}
          {shown.slice(0, limit).map((p) => (
            <div className="paper-line" key={p.wid}>
              <span className="t">
                <Link prefetch={false} href={`/paper/${p.wid}/${suffix}`}>{cleanTitle(p.title) || p.wid}</Link>
                {authorLine(p.authors, p.n_authors) && <span className="pl-authors">{authorLine(p.authors, p.n_authors)}</span>}
              </span>
              <span className="chip chip-fid">
                {p.abstract_only ? "Summary only" : "Full text read"}</span>
              {p.year && <span className="y">{p.year}</span>}
              {p.venue && <span className="y">{p.venue}</span>}
              {doiUrl(p.doi) && (
                <a className="y" href={doiUrl(p.doi) ?? undefined} target="_blank" rel="noopener noreferrer">
                  doi:{bareDoi(p.doi)}</a>
              )}
              {p.is_oa && <span className="y" title={OA_NOTE}>Free to read</span>}
              <DevKV title="" data={p as any} />
            </div>
          ))}
          {shown.length > limit && (
            <p><button type="button" className="cta" onClick={() => setLimit((n) => n + 60)}>Show {Math.min(60, shown.length - limit)} more ({shown.length - limit} left)</button></p>
          )}
          </div>
        </div>
      )}
    </>
  );
}

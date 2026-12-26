"use client";
import { cleanTitle } from "../../lib/text";
import { authorLine } from "../../lib/authors";
import type { LanguagePack, LibraryManifest, PaperSummary } from "../../lib/types";
import { DevKV } from "../components/DevMode";
import { useCallback, useDeferredValue, useEffect, useMemo, useRef, useState } from "react";
import { LoadingCards } from "../components/States";
import { Select, TextInput } from "../components/Controls";
import ExportButtons from "../components/ExportButtons";
import LibraryNote from "../components/LibraryNote";
import PaperLine from "./PaperLine";
import { OA_NOTE } from "../../lib/authors";
import { asset } from "../../lib/basePath";
import { libParam, LIBRARY_EVENT } from "../../lib/activeLibrary";
import { FIRST_ROWS, mergePapers, pickPapers, type PaperRow, type PaperSort, type PaperSource } from "../../lib/papersList";

type Lib = Pick<LibraryManifest, "slug" | "name" | "short_name" | "n_papers" | "snapshot_path" | "not_advice_note"> & { n_summary: number };
const SORTS = ["title", "year-new", "year-old", "full-first"];
const n = (x: number) => x.toLocaleString("en");

// Every paper by default; one library when the address says so (?lib=) or the reader picks one here. `first`: the newest
// papers of the whole site, drawn at build time. The rest comes from the libraries' own lists, read when needed.
export default function PapersPageClient({ lang, first, total, abstractOnly, libs }: {
  lang: LanguagePack; first: PaperRow[]; total: number; abstractOnly: number; libs: Lib[];
}) {
  // The library (lib), what we had (src) and the order (sort) are kept in the address, so a copied link shows the same
  // list. The words typed into "Find a title" are not: they stay in the page.
  const [slug, setSlug] = useState<string | null>(null);
  const [source, setSource] = useState<PaperSource>("all");
  const [sort, setSort] = useState<PaperSort>("listed");
  const [find, setFind] = useState("");
  const wanted = useDeferredValue(find);
  const [limit, setLimit] = useState(FIRST_ROWS);
  const [ready, setReady] = useState(false);            // the page's JavaScript runs: buttons can be offered
  const [files, setFiles] = useState<Record<string, PaperSummary[]>>({});
  const [failed, setFailed] = useState(false);
  const asked = useRef(new Map<string, Promise<PaperSummary[]>>());

  useEffect(() => {
    const readLib = () => { const s = libParam(); setSlug(libs.some((l) => l.slug === s) ? s : null); setLimit(FIRST_ROWS); };
    const q = new URLSearchParams(window.location.search);
    const s = q.get("src"), o = q.get("sort");
    if (s === "full" || s === "abstract") setSource(s);
    if (o && SORTS.includes(o)) setSort(o as PaperSort);
    readLib(); setReady(true);
    window.addEventListener(LIBRARY_EVENT, readLib);
    window.addEventListener("popstate", readLib);
    return () => { window.removeEventListener(LIBRARY_EVENT, readLib); window.removeEventListener("popstate", readLib); };
  }, [libs]);
  const remember = (key: string, value: string, dflt: string) => {
    try {
      const u = new URL(window.location.href);
      if (value === dflt) u.searchParams.delete(key); else u.searchParams.set(key, value);
      window.history.replaceState(window.history.state, "", u.pathname + u.search + u.hash);
    } catch { /* sandboxed */ }
  };

  /** One library's list, asked for once; a failed request may be tried again. */
  const load = useCallback((l: Lib): Promise<PaperSummary[]> => {
    let p = asked.current.get(l.slug);
    if (!p) {
      p = fetch(asset(`${l.snapshot_path}/papers.json`)).then(async (r) => {
        if (!r.ok) throw new Error(String(r.status));
        const items = ((await r.json()) as { items: PaperSummary[] }).items;
        setFiles((f) => ({ ...f, [l.slug]: items }));
        return items;
      });
      p.catch(() => asked.current.delete(l.slug));
      asked.current.set(l.slug, p);
    }
    return p;
  }, []);
  const lib = libs.find((l) => l.slug === slug) ?? null;
  const all = !lib;
  const scope = useMemo(() => (lib ? [lib] : libs), [lib, libs]);
  // with every library together, the first rows are already here: nothing is fetched until they are not enough
  const [more, setMore] = useState(false);
  const need = ready && (!all || more || source !== "all" || sort !== "listed" || find.trim() !== "");
  const fetchScope = useCallback(() => {
    setFailed(false);
    Promise.all(scope.map(load)).catch(() => setFailed(true));
  }, [scope, load]);
  useEffect(() => { if (need) fetchScope(); }, [need, fetchScope]);

  const have = scope.filter((l) => files[l.slug]).length;
  const complete = have === scope.length;
  const rows = useMemo(() => (complete ? mergePapers(scope.map((l) => ({ slug: l.slug, items: files[l.slug] }))) : null), [complete, scope, files]);
  const shown = useMemo(() => (rows ? pickPapers(rows, { source, sort, find: wanted, all }) : all && !(failed && need) ? first : []), [rows, source, sort, wanted, all, first, failed, need]);
  const waiting = need && !complete && !failed;
  const count = rows ? shown.length : total;            // before the lists are read, only the unfiltered total is known
  const papersIn = rows ? rows.length : lib ? lib.n_papers : total;
  const onlySummary = lib ? lib.n_summary : abstractOnly;
  // drawn again only when the results change, not on every letter typed: the letter shows at once, the list follows
  const lines = useMemo(() => {
    const short = new Map(libs.map((l) => [l.slug, l.short_name]));
    return shown.slice(0, limit).map((p) => (
      <PaperLine key={p.wid} note={false} p={p} lib={lib ? lib.slug : p.libs[0]} where={all ? p.libs.map((s) => short.get(s) ?? s).join(", ") : undefined}>
        <DevKV title="" data={p as any} />
      </PaperLine>
    ));
  }, [shown, limit, lib, all, libs]);

  const pickLibrary = (s: string) => {
    remember("lib", s, "");
    window.dispatchEvent(new CustomEvent(LIBRARY_EVENT, { detail: { slug: s || null } }));   // this page and the footer
  };
  const pickSort = (v: string) => {
    const s = (all && v === "year-new" ? "listed" : v) as PaperSort;
    setSort(s); remember("sort", s, "listed");
  };
  const exportRows = async () => {
    const lists = await Promise.all(scope.map(async (l) => ({ slug: l.slug, items: await load(l) })));
    return pickPapers(mergePapers(lists), { source, sort, find, all }).map((p) => ({
      paper_id: p.wid, title: cleanTitle(p.title), authors: authorLine(p.authors, p.n_authors) ?? "",
      year: p.year ?? "", venue: p.venue ?? "", doi: p.doi ?? "",
      text_read: p.abstract_only ? "abstract only" : "full text",
      free_copy_openalex: p.is_oa == null ? "" : p.is_oa ? "yes" : "none known",
      libraries: (all ? p.libs : [lib!.slug]).join("; ") }));
  };

  return (
    <>
      <div className="hero page-head">
        <h1>{lang.ui.all_papers}</h1>
        <p className="lede">
          {lib ? <>The {n(papersIn)} papers in the <em>{lib.name}</em> library.</>
               : <>All {n(total)} papers, from {libs.length} libraries, newest first unless you sort them.</>}
          {" "}For {n(onlySummary)} of them we only had the summary; those are marked, because we know less about them than the rest.
        </p>
      </div>
      <div className="page-grid">
        <aside className="page-aside" aria-label="Filters">
          <div className="filters">
            <label>
              Library
              <Select value={slug ?? ""} onChange={(e) => pickLibrary(e.target.value)}>
                <option value="">All libraries</option>
                {libs.map((l) => <option key={l.slug} value={l.slug}>{l.name}</option>)}
              </Select>
            </label>
            <label>
              What we had
              <Select value={source} onChange={(e) => { setSource(e.target.value as PaperSource); setLimit(FIRST_ROWS); remember("src", e.target.value, "all"); }}>
                <option value="all">Everything</option>
                <option value="full">{lang.full_text.label}</option>
                <option value="abstract">{lang.abstract_only.label}</option>
              </Select>
            </label>
            <label>
              Sort
              <Select value={all && sort === "listed" ? "year-new" : sort} onChange={(e) => pickSort(e.target.value)}>
                {!all && <option value="listed">As listed</option>}
                <option value="title">title, A to Z</option>
                <option value="year-new">year, newest first</option>
                <option value="year-old">year, oldest first</option>
                <option value="full-first">full text first</option>
              </Select>
            </label>
            <label>
              Find a title
              <TextInput value={find} onChange={(e) => { setFind(e.target.value); setLimit(FIRST_ROWS); }} placeholder="Words in a title" />
            </label>
            <span className="count">{waiting ? "Counting…" : need && !rows ? "Not counted" : `${n(count)} of ${n(papersIn)}`}</span>
            <ExportButtons name={`researchmap-papers-${slug ?? "all"}`} rows={exportRows} />
          </div>
        </aside>
        <div className="page-main">
          {lib ? <LibraryNote note={lib.not_advice_note} />
               : <p className="small muted">These are research papers, not advice. Each library&apos;s own list carries its note.</p>}
          <p className="small muted">“Free to read”: {OA_NOTE}</p>
          {failed && (
            <p role="alert">Some of the paper lists did not load. <button type="button" className="btn btn-quiet" onClick={fetchScope}>Try again</button></p>
          )}
          {waiting && all && <p role="status" className="small muted">Reading the lists: {have} of {scope.length} libraries.</p>}
          {waiting && !all && <LoadingCards label="Loading the paper list…" count={4} />}
          {rows && shown.length === 0 && <p role="status" className="muted">No paper in this list matches. Clear the filter or the words above.</p>}
          <div className="paper-lines" aria-busy={waiting || undefined}>
            {lines}
          </div>
          {ready && !failed && (all || rows) && count > limit && (
            <p><button type="button" className="cta" disabled={waiting} onClick={() => { setMore(true); setLimit((x) => x + FIRST_ROWS); }}>
              Show {Math.min(FIRST_ROWS, count - limit)} more ({n(count - limit)} left)</button></p>
          )}
          <noscript><p>These are the {first.length} newest of {n(total)} papers. Every paper is in its library&apos;s full list, below.</p></noscript>
        </div>
      </div>
    </>
  );
}

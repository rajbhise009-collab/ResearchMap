"use client";
import { cleanTitle } from "../../lib/text";
// The evidence matrix as a working table: search the papers, filter by the kind of mark, sort, and open any cell to see
// exactly which paper and which finding it joins. The header row and the paper column stay in view while it scrolls; on a
// phone the same data is a list of paper cards. Every mark is a shape and a word. Nothing here is a new judgement: the
// marks are the library's own records, computed by code (backend/app/api/matrix.py).
import Link from "next/link";
import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { Glyph, type GlyphShape } from "./Glyph";
import { Select, TextInput } from "./Controls";
import type { MatrixData } from "./EvidenceMatrix";
import ExportButtons from "./ExportButtons";

const WORD: Record<string, string> = { supports: "Supports", conflicts: "Conflicts", "partly addresses": "Partly addresses" };
const SHAPE: Record<string, GlyphShape> = { supports: "dot", conflicts: "diamond", "partly addresses": "half" };
type Sort = "title" | "year-new" | "year-old" | "most";

import { LabelBadge } from "./LabelBadge";
import { useLabels, labelOf, labelKey } from "../../lib/labels";
import { useHashParam } from "../../lib/urlstate";

export default function MatrixExplorer({ m, libQuery = "" }: { m: MatrixData; libQuery?: string }) {
  const [q, setQ] = useState("");
  const [mark, setMark] = useState("");
  const [sort, setSort] = useState<Sort>("most");
  // Verification label: keeps only the findings (columns) that carry it, and the papers that touch them. In the address.
  const lx = useLabels();
  const [labelParam, setLabelParam] = useHashParam("label");
  const label = lx.names.some((n) => labelKey(n) === labelParam) ? (labelParam as string) : "all";
  const findings = useMemo(() => label === "all" ? m.findings
    : m.findings.filter((f) => labelKey(labelOf(lx, f.slug).name) === label), [m, lx, label]);
  // When every finding shown carries the same label, with no date or review queued, it is said once above the list.
  const sameLabel = useMemo(() => {
    const ls = findings.map((f) => labelOf(lx, f.slug));
    return ls.length > 1 && ls.every((l) => l.index === ls[0].index && !l.since && !l.pending);
  }, [findings, lx]);
  const [open, setOpen] = useState<{ wid: string; finding: string } | null>(null);
  // Expand the same element: the detail grows out of the cell that was pressed (a FLIP from the cell's box, transform
  // and opacity only, 480 ms soft ease-out). It is the same object, the cell, shown at full size. Reduced motion: none.
  const from = useRef<DOMRect | null>(null);
  const detail = useRef<HTMLElement>(null);
  useLayoutEffect(() => {
    const el = detail.current, b = from.current;
    from.current = null;
    if (!el || !b || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const t = el.getBoundingClientRect();
    if (!t.width || !t.height) return;
    el.animate([{ transformOrigin: "0 0", opacity: 0.4,
                  transform: `translate(${b.left - t.left}px, ${b.top - t.top}px) scale(${b.width / t.width}, ${b.height / t.height})` },
                { transformOrigin: "0 0", opacity: 1, transform: "none" }],
               { duration: 480, easing: "cubic-bezier(0.22, 1, 0.36, 1)" });
  }, [open]);
  // Only one of the two layouts is in the page: the paper cards on a phone, the full table from 701 px. (Both at once
  // doubled the cells the browser had to build before the first paint.)
  const [wide, setWide] = useState(false);
  useEffect(() => {
    const mq = window.matchMedia("(min-width: 701px)");
    const sync = () => setWide(mq.matches);
    sync();
    mq.addEventListener("change", sync);
    return () => mq.removeEventListener("change", sync);
  }, []);

  const at = useMemo(() => new Map(m.cells.map((c) => [`${c.wid}|${c.finding}`, c.mark])), [m]);
  const perPaper = useMemo(() => {
    const n = new Map<string, number>();
    m.cells.forEach((c) => n.set(c.wid, (n.get(c.wid) ?? 0) + 1));
    return n;
  }, [m]);
  const perFinding = useMemo(() => {
    const n = new Map<string, Record<string, number>>();
    m.cells.forEach((c) => { const r = n.get(c.finding) ?? {}; r[c.mark] = (r[c.mark] ?? 0) + 1; n.set(c.finding, r); });
    return n;
  }, [m]);
  const papers = useMemo(() => {
    const needle = q.trim().toLowerCase();
    const shownF = new Set(findings.map((f) => f.slug));
    const cells = m.cells.filter((c) => shownF.has(c.finding));
    const withMark = mark ? new Set(cells.filter((c) => c.mark === mark).map((c) => c.wid)) : null;
    const withLabel = label !== "all" ? new Set(cells.map((c) => c.wid)) : null;
    const list = m.papers.filter((p) => (!needle || (p.title ?? p.wid).toLowerCase().includes(needle)) && (!withMark || withMark.has(p.wid))
      && (!withLabel || withLabel.has(p.wid)));
    const by = {
      title: (a: typeof list[0], b: typeof list[0]) => (a.title ?? a.wid).localeCompare(b.title ?? b.wid),
      "year-new": (a: typeof list[0], b: typeof list[0]) => (b.year ?? 0) - (a.year ?? 0),
      "year-old": (a: typeof list[0], b: typeof list[0]) => (a.year ?? 9999) - (b.year ?? 9999),
      most: (a: typeof list[0], b: typeof list[0]) => (perPaper.get(b.wid) ?? 0) - (perPaper.get(a.wid) ?? 0),
    }[sort];
    return [...list].sort(by);
  }, [m, q, mark, sort, perPaper, findings, label]);

  const finding = open ? m.findings.find((f) => f.slug === open.finding) : null;
  const paper = open ? m.papers.find((p) => p.wid === open.wid) : null;
  const openMark = open ? at.get(`${open.wid}|${open.finding}`) : null;

  const readOf = useMemo(() => new Map(m.papers.map((p) => [p.wid, p.abstract_only])), [m]);
  // What was read for the paper in this cell: the full text, or the abstract only (unknown: nothing said).
  const readWord = (wid: string) => { const a = readOf.get(wid); return a === false ? "full text" : a === true ? "abstract" : null; };
  const cell = (wid: string, slug: string) => {
    const k = at.get(`${wid}|${slug}`);
    if (!k) return <span className="muted"><span className="sr-only">No link</span><span aria-hidden="true">–</span></span>;
    const on = open?.wid === wid && open?.finding === slug;
    const rw = readWord(wid);
    return (
      <button type="button" className="mx-cell" aria-pressed={on}
              onClick={(e) => { from.current = on ? null : e.currentTarget.getBoundingClientRect(); setOpen(on ? null : { wid, finding: slug }); }}>
        <Glyph shape={SHAPE[k] ?? "dot"} /> {WORD[k] ?? k}
        {rw && <span className="mx-read"><span className="sr-only">, read from the </span>{rw}</span>}
      </button>
    );
  };
  const countLine = (f: MatrixData["findings"][0], n: number) => {
    const ft = f.n_fulltext;
    return `${n} ${n === 1 ? "study" : "studies"}${ft == null ? "" : `, ${ft} read in full`}`;
  };

  return (
    <div className="matrix mx">
      <div className="mx-controls" role="search" aria-label="Filter the matrix">
        <label className="mx-field"><span className="small muted">Search papers</span>
          <TextInput type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Words in a title" /></label>
        <label className="mx-field"><span className="small muted">Mark</span>
          <Select value={mark} onChange={(e) => setMark(e.target.value)}>
            <option value="">All marks</option>
            {Object.keys(m.marks).map((k) => <option key={k} value={k}>{WORD[k] ?? k}</option>)}
          </Select></label>
        <label className="mx-field"><span className="small muted">Checked how far</span>
          <Select value={label} onChange={(e) => setLabelParam(e.target.value === "all" ? null : e.target.value)}>
            <option value="all">Any label</option>
            {lx.names.map((n) => <option key={n} value={labelKey(n)}>{n}</option>)}
          </Select></label>
        <label className="mx-field"><span className="small muted">Sort by</span>
          <Select value={sort} onChange={(e) => setSort(e.target.value as Sort)}>
            <option value="most">Most findings first</option><option value="title">Title</option>
            <option value="year-new">Year, newest first</option><option value="year-old">Year, oldest first</option>
          </Select></label>
        <p className="small muted mx-count" aria-live="polite"><span className="tnum mono">{papers.length}</span> of <span className="tnum mono">{m.papers.length}</span> papers</p>
        <ExportButtons name="researchmap-evidence-matrix" rows={() => papers.map((p) => ({
          paper_id: p.wid, title: cleanTitle(p.title), year: p.year ?? "",
          text_read: p.abstract_only === false ? "full text" : p.abstract_only === true ? "abstract only" : "",
          ...Object.fromEntries(findings.map((f) => [f.headline, at.get(`${p.wid}|${f.slug}`) ?? ""])),
        }))} />
      </div>

      {wide && <div className="matrix-scroll mx-wide" role="region" aria-label="Papers against findings (scrolls both ways)" tabIndex={0}>
        <table>
          <caption className="sr-only">Papers against findings</caption>
          <thead>
            <tr>
              <th scope="col">Paper</th>
              {findings.map((f) => {
                const i = m.findings.indexOf(f);
                const c = perFinding.get(f.slug) ?? {};
                const n = Object.values(c).reduce((a, b) => a + b, 0);
                return (
                  <th scope="col" key={f.slug}>
                    <a href={`#finding-${i + 1}`}>F{i + 1}</a>
                    <span className="mx-n small muted tnum mono">{n} {n === 1 ? "study" : "studies"}</span>
                    {f.n_fulltext != null && <span className="mx-n small muted tnum mono">{f.n_fulltext} full text</span>}
                  </th>
                );
              })}
            </tr>
          </thead>
          <tbody>
            {papers.map((p) => (
              <tr key={p.wid}>
                <th scope="row">
                  <Link prefetch={false} href={`/paper/${p.wid}/${libQuery}`}>{cleanTitle(p.title) || p.wid}</Link>
                  {p.year ? <span className="muted"> (<span className="tnum mono">{p.year}</span>)</span> : null}
                </th>
                {findings.map((f) => <td key={f.slug}>{cell(p.wid, f.slug)}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
      </div>}

      {!wide && <ul className="mx-cards" aria-label="Papers and their findings">
        {papers.map((p) => (
          <li key={p.wid}>
            <Link prefetch={false} href={`/paper/${p.wid}/${libQuery}`}>{cleanTitle(p.title) || p.wid}</Link>
            {p.year ? <span className="muted"> (<span className="tnum mono">{p.year}</span>)</span> : null}
            <ul>
              {findings.filter((f) => at.has(`${p.wid}|${f.slug}`)).map((f) => (
                <li key={f.slug}>{cell(p.wid, f.slug)} <span className="small">F{m.findings.indexOf(f) + 1}</span></li>
              ))}
            </ul>
          </li>
        ))}
      </ul>}
      {!papers.length && <p className="muted">No paper matches. Clear the search or the mark filter.</p>}

      {open && finding && paper && openMark && (<>
        <div className="stage-backdrop mx-stage" aria-hidden="true" onClick={() => setOpen(null)} />
        <aside className="mx-detail" aria-label="The selected cell" ref={detail}>
          <p className="status"><Glyph shape={SHAPE[openMark] ?? "dot"} /> {WORD[openMark] ?? openMark}</p>
          <p><Link prefetch={false} href={`/paper/${paper.wid}/${libQuery}`}>{cleanTitle(paper.title) || paper.wid}</Link>{paper.year ? <> (<span className="tnum mono">{paper.year}</span>)</> : null}</p>
          <p className="small muted">{m.marks[openMark]}</p>
          <p className="small">Text read: {paper.abstract_only === false ? "the full text" : paper.abstract_only === true ? "the abstract only" : "not recorded"}
            {paper.is_oa != null && <> · Free copy: {paper.is_oa ? "yes" : "none known"} <span className="muted">(OpenAlex)</span></>}</p>
          <p>Finding: <Link prefetch={false} href={`/gap/${finding.slug}/${libQuery}`} title={finding.headline_full}>{finding.headline}</Link></p>
          <p><LabelBadge slug={finding.slug} /></p>
          <button type="button" className="btn btn-quiet" onClick={() => setOpen(null)}>Close</button>
        </aside>
      </>)}

      <h2 className="small">Findings</h2>
      {sameLabel && <p className="small muted mx-label-once">All {findings.length} findings carry the same label: <LabelBadge slug={findings[0].slug} /></p>}
      <ol className="small matrix-findings">
        {findings.map((f) => { const i = m.findings.indexOf(f); return (
          <li key={f.slug} id={`finding-${i + 1}`} value={i + 1}><Link prefetch={false} href={`/gap/${f.slug}/${libQuery}`} title={f.headline_full}>{f.headline}</Link>
            {f.n_papers != null && <span className="muted"> ({countLine(f, f.n_papers)})</span>}
            {!sameLabel && <>{" "}<LabelBadge slug={f.slug} /></>}</li>
        ); })}
      </ol>
      <h2 className="small">What the marks mean</h2>
      <ul className="small">
        {Object.entries(m.marks).map(([k, v]) => <li key={k}><strong>{WORD[k] ?? k}</strong>: {v}</li>)}
      </ul>
      <p className="small muted">Marks are computed by code from the library&rsquo;s own records. A disagreement was audited (by AI during the build) only where its record says so. Each cell says what was read for its paper: the full text or the abstract only; each finding counts its studies and how many were read in full. Whether a free copy exists online (OpenAlex) is a different fact, shown when a cell is opened and on the paper page.</p>
    </div>
  );
}

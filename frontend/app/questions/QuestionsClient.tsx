"use client";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

interface Item { qid: string; kind: string; library: string; title: string; title_full?: string; first_seen: string | null;
                 statusKey: string; events: number }
const GLYPH: Record<string, string> = { open: "○", partly: "◐", addressed: "●", real: "◆", "set-aside": "◇",
                                        unchecked: "△", gone: "–" };

export default function QuestionsClient({ items, libs, statuses }: {
  items: Item[]; libs: Array<{ slug: string; name: string }>; statuses: Record<string, string>;
}) {
  const [lib, setLib] = useState("");
  const [kind, setKind] = useState("");
  const [status, setStatus] = useState("");
  const [q, setQ] = useState("");
  const libName = useMemo(() => new Map(libs.map((l) => [l.slug, l.name])), [libs]);
  // ?lib=<slug> (from a library page) preselects that library
  useEffect(() => {
    const l = new URLSearchParams(window.location.search).get("lib");
    if (l && libs.some((x) => x.slug === l)) setLib(l);
  }, [libs]);
  const shown = items.filter((i) => (!lib || i.library === lib) && (!kind || i.kind === kind)
    && (!status || i.statusKey === status) && (!q || i.title.toLowerCase().includes(q.toLowerCase())));
  const counts = shown.reduce<Record<string, number>>((m, i) => ({ ...m, [i.statusKey]: (m[i.statusKey] || 0) + 1 }), {});
  return (
    <>
      <form className="filters" role="search" onSubmit={(e) => e.preventDefault()}>
        <label>Search the titles<input type="search" value={q} onChange={(e) => setQ(e.target.value)}
                                         placeholder="e.g. red meat" /></label>
        <label>Library<select value={lib} onChange={(e) => setLib(e.target.value)}>
          <option value="">All libraries</option>
          {libs.map((l) => <option key={l.slug} value={l.slug}>{l.name}</option>)}</select></label>
        <label>Kind<select value={kind} onChange={(e) => setKind(e.target.value)}>
          <option value="">All kinds</option><option value="open question">Open questions</option>
          <option value="disagreement">Disagreements</option><option value="limitation">Limitations</option></select></label>
        <label>Status<select value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">Any status</option>
          {Object.entries(statuses).map(([k, w]) => <option key={k} value={k}>{w}</option>)}</select></label>
      </form>
      <p className="counts" aria-live="polite">
        <strong>{shown.length} of {items.length} records</strong>
        {Object.entries(counts).map(([k, n]) => <span key={k}>{GLYPH[k]} {statuses[k]}: {n}</span>)}
      </p>
      {shown.length === 0 ? (
        <p className="empty-state">No record matches these filters. Clear the search or choose “All”.</p>
      ) : (
        <ul className="record-list">
          {shown.map((i) => (
            <li key={i.qid}>
              <span className="rl-meta"><span className={`status status-${i.statusKey}`}>
                <span className="glyph" aria-hidden="true">{GLYPH[i.statusKey]}</span>{statuses[i.statusKey]}</span>
                {" · "}{i.kind} · {libName.get(i.library) ?? i.library}</span>
              <Link className="rl-title" href={`/q/${i.qid}/`} title={i.title_full}>{i.title}</Link>
              <span className="rl-meta">Record {i.qid} · first seen {i.first_seen ?? "unknown"} · {i.events} event{i.events === 1 ? "" : "s"}</span>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

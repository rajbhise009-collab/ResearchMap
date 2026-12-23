"use client";
// The Saved screen: every watched question with the day it was saved and its changes since then (lib/watch.ts reads
// each question's public dated history), an Unwatch per row, and a hold-to-confirm "clear all"; then everything else
// this browser keeps for the site, with a hold-to-confirm "clear everything". There is no settings screen and no
// account (docs/decisions.md, 2026-12-16): this page is the one place to see and clear what is kept. Until the list is
// read, a skeleton the same shape as the rows holds the space.
import { useEffect, useState } from "react";
import Link from "next/link";
import { asset } from "../../lib/basePath";
import { readWatched, recordTitle, toggleWatch, WATCH_EVENT } from "../../lib/watch";
import { clearSaved, clearEverything, keptInThisBrowser, type Kept } from "../../lib/localData";
import HoldButton from "../components/HoldButton";
import { Select, TextInput } from "../components/Controls";
import Handoff from "../components/Handoff";
import { Tabs } from "../components/ui-interactive";
import { SavedItems, SavedExport, ClearSavedItems, HistorySwitch } from "./SavedItems";

type Row = { qid: string; title: string; since: string; changes: Array<{ date: string; event: string }>; missing?: boolean };

async function load(): Promise<Row[]> {
  const w = readWatched();
  const rows = await Promise.all(Object.entries(w).map(async ([qid, { since }]) => {
    try {
      const r = await fetch(asset(`/data/questions/${qid}.json`));
      if (!r.ok) return { qid, title: qid, since, changes: [], missing: true };
      const q = await r.json();
      const changes = (q.history || []).filter((e: { date: string | null }) => e.date && e.date > since);
      return { qid, title: await recordTitle(q), since, changes };
    } catch { return { qid, title: qid, since, changes: [], missing: true }; }
  }));
  return rows;
}

export default function SavedClient() {
  return (
    <>
      <Tabs label="What is saved" tabs={[
        { id: "questions", label: "Questions", panel: <SavedList /> },
        { id: "papers", label: "Papers", panel: <SavedItems type="paper" /> },
        { id: "searches", label: "Searches", panel: <><HistorySwitch /><SavedItems type="search" /></> },
      ]} />
      <h2 id="export-h">Export everything saved</h2>
      <SavedExport />
      <ClearSavedItems />
      <KeptHere />
    </>
  );
}

function KeptHere() {
  const [kept, setKept] = useState<Kept[] | null>(null);
  useEffect(() => {
    const sync = () => setKept(keptInThisBrowser());
    sync();
    for (const ev of ["researchmap:theme", WATCH_EVENT, "researchmap:library"]) window.addEventListener(ev, sync);
    return () => { for (const ev of ["researchmap:theme", WATCH_EVENT, "researchmap:library"]) window.removeEventListener(ev, sync); };
  }, []);
  return (
    <>
      <h2 id="kept-h">What this browser keeps</h2>
      <p className="small muted">Kept in this browser only and never sent. Search text is never sent. Searches are kept only if you save one or turn on recent searches, and then only in this browser; see <Link prefetch={false} href="/privacy/">Privacy</Link>.</p>
      {kept === null ? <p className="muted" aria-busy="true">Reading…</p> : (
        <ul className="kept-list">
          {kept.map((k) => <li key={k.key}><strong>{k.what}</strong>: {k.value ?? <span className="muted">nothing kept</span>}</li>)}
        </ul>
      )}
      <HoldButton label="Hold to clear everything" doneLabel="Cleared from this browser"
                  disabled={!!kept && kept.every((k) => k.value === null)}
                  onConfirm={() => { clearEverything(); setKept(keptInThisBrowser()); }} />
    </>
  );
}

const SORTS: Record<string, [string, (a: Row, b: Row) => number]> = {
  changed: ["Most changes first", (a, b) => b.changes.length - a.changes.length || b.since.localeCompare(a.since)],
  newest: ["Saved most recently", (a, b) => b.since.localeCompare(a.since) || a.title.localeCompare(b.title)],
  title: ["Title, A to Z", (a, b) => a.title.localeCompare(b.title)],
};

function SavedList() {
  const [rows, setRows] = useState<Row[] | null>(null);
  const [q, setQ] = useState("");
  const [sort, setSort] = useState("changed");
  useEffect(() => {
    let live = true;
    const go = () => load().then((r) => { if (live) setRows(r); });
    go();
    window.addEventListener(WATCH_EVENT, go);
    return () => { live = false; window.removeEventListener(WATCH_EVENT, go); };
  }, []);

  if (rows === null) {
    return (
      <ul className="saved-list" aria-busy="true" aria-label="Loading your saved questions">
        {[0, 1, 2].map((i) => <li key={i} className="saved-row skel-row" aria-hidden="true"><span className="skel-block skel-line" /><span className="skel-block skel-line short" /></li>)}
      </ul>
    );
  }
  if (rows.length === 0) {
    return (
      <Handoff className="empty-state">
        <p><strong>Nothing saved yet.</strong> Press <em>Watch</em> on any question and it shows here, with what changed
          since. <Link prefetch={false} href="/questions/">Browse the questions</Link>.</p>
      </Handoff>
    );
  }
  return (
    <Handoff>
      <h2 id="saved-h">{rows.length} {rows.length === 1 ? "question" : "questions"} saved</h2>
      {rows.length > 3 && (
        <form className="filters" role="search" onSubmit={(e) => e.preventDefault()} aria-label="Filter your saved questions">
          <label>Search the titles<TextInput type="search" value={q} onChange={(e) => setQ(e.target.value)} /></label>
          <label>Sort<Select value={sort} onChange={(e) => setSort(e.target.value)}>
            {Object.entries(SORTS).map(([k, [label]]) => <option key={k} value={k}>{label}</option>)}</Select></label>
        </form>
      )}
      <ul className="saved-list stagger">
        {rows.filter((r) => !q || r.title.toLowerCase().includes(q.toLowerCase())).sort(SORTS[sort][1]).map((r) => (
          <li key={r.qid} className="saved-row">
            <div className="saved-main">
              {r.missing ? <span>{r.title} <span className="muted small">(this record could not be read)</span></span>
                : <Link prefetch={false} href={`/q/${r.qid}/`}>{r.title}</Link>}
              <p className="small muted">Saved on {r.since}.{" "}
                {r.changes.length === 0 ? "No changes since."
                  : `${r.changes.length} ${r.changes.length === 1 ? "change" : "changes"} since; latest ${r.changes[r.changes.length - 1].date}: ${r.changes[r.changes.length - 1].event}.`}
              </p>
            </div>
            <button type="button" className="btn btn-quiet" onClick={() => toggleWatch(r.qid)}>Unwatch</button>
          </li>
        ))}
      </ul>
      <h2 id="clear-h">Clear the list</h2>
      <p className="small muted">This removes every saved question from this browser. It cannot be undone.</p>
      <HoldButton label="Hold to clear all saved" doneLabel="Saved list cleared" onConfirm={clearSaved} />
    </Handoff>
  );
}

"use client";
// Saved papers or saved searches (lib/saved.ts): rename, delete, sort, filter, and export what is saved as JSON or CSV.
// Kept in this browser only; nothing is sent.
import Link from "next/link";
import { useEffect, useState } from "react";
import { readSaved, renameSaved, removeSaved, clearAllSaved, readWatchedForExport, download, toCSV, SAVED_EVENT, type SavedItem } from "../../lib/saved";
import { Select, TextInput } from "../components/Controls";
import HoldButton from "../components/HoldButton";
import { StateBox } from "../components/ui-kit";
import { toast } from "../../lib/toast";
import RunSearch from "../components/RunSearch";
import { historyOn, setHistoryOn } from "../../lib/saved";

const SORTS: Record<string, [string, (a: SavedItem, b: SavedItem) => number]> = {
  newest: ["Saved most recently", (a, b) => b.at.localeCompare(a.at)],
  oldest: ["Saved first", (a, b) => a.at.localeCompare(b.at)],
  title: ["Name, A to Z", (a, b) => (a.name ?? a.title).localeCompare(b.name ?? b.title)],
};

export function SavedItems({ type }: { type: SavedItem["type"] }) {
  const [items, setItems] = useState<SavedItem[] | null>(null);
  const [q, setQ] = useState("");
  const [sort, setSort] = useState("newest");
  const [editing, setEditing] = useState<string | null>(null);
  useEffect(() => {
    const sync = () => setItems(readSaved().filter((x) => x.type === type));
    sync(); addEventListener(SAVED_EVENT, sync); return () => removeEventListener(SAVED_EVENT, sync);
  }, [type]);
  if (items === null) return <p className="muted" aria-busy="true">Reading…</p>;
  if (!items.length) {
    return type === "paper"
      ? <StateBox title="No papers saved yet">Press <em>Save</em> on any paper page and it shows here. <Link prefetch={false} href="/papers/">Browse the papers</Link>.</StateBox>
      : <StateBox title="No searches saved yet">After a search, press <em>Save this search</em>. The text stays in this browser. <Link prefetch={false} href="/library/">Search a library</Link>.</StateBox>;
  }
  const shown = items.filter((x) => !q || (x.name ?? x.title).toLowerCase().includes(q.toLowerCase())).sort(SORTS[sort][1]);
  return (
    <>
      <form className="filters" role="search" onSubmit={(e) => e.preventDefault()} aria-label={`Filter your saved ${type}s`}>
        <label>Filter by name<TextInput type="search" value={q} onChange={(e) => setQ(e.target.value)} /></label>
        <label>Sort<Select value={sort} onChange={(e) => setSort(e.target.value)}>
          {Object.entries(SORTS).map(([k, [label]]) => <option key={k} value={k}>{label}</option>)}</Select></label>
      </form>
      <ul className="saved-list stagger">
        {shown.map((x) => {
          const href = x.type === "paper" ? `/paper/${x.ref}/${x.lib ? `?lib=${x.lib}` : ""}` : `/library/${x.lib ? `${x.lib}/` : ""}`;
          return (
            <li key={x.id} className="saved-row">
              <div className="saved-main">
                {editing === x.id ? (
                  <form onSubmit={(e) => { e.preventDefault(); const v = new FormData(e.currentTarget).get("n"); renameSaved(x.id, String(v ?? "")); setEditing(null); toast("Renamed", "info"); }}
                        className="rename-form">
                    <TextInput name="n" defaultValue={x.name ?? x.title} aria-label="New name" autoFocus maxLength={160} />
                    <button className="btn" type="submit">Save name</button>
                    <button className="btn btn-quiet" type="button" onClick={() => setEditing(null)}>Cancel</button>
                  </form>
                ) : x.type === "search" ? (
                  <RunSearch q={x.title} lib={x.lib}>{x.name ?? x.title}</RunSearch>
                ) : (
                  <Link prefetch={false} href={href}>{x.name ?? x.title}</Link>
                )}
                <p className="small muted">{x.type === "search" ? <>Search{x.name ? <>: &ldquo;{x.title}&rdquo;</> : null}{x.lib ? ` in ${x.lib}` : ""}; opening it runs it again. </> : null}
                  Saved on {x.at}.</p>
              </div>
              <span className="saved-acts">
                <button type="button" className="btn btn-quiet" onClick={() => setEditing(x.id)}>Rename</button>
                <button type="button" className="btn btn-quiet" onClick={() => { removeSaved(x.id); toast("Removed from Saved", "info"); }}>Delete</button>
              </span>
            </li>
          );
        })}
      </ul>
      {shown.length === 0 && <p className="muted">Nothing saved matches that filter.</p>}
    </>
  );
}

/** The switch for recent searches: off unless the reader turns it on. Turning it off deletes the list. */
export function HistorySwitch() {
  const [on, setOn] = useState<boolean | null>(null);
  useEffect(() => { const s = () => setOn(historyOn()); s(); addEventListener(SAVED_EVENT, s); return () => removeEventListener(SAVED_EVENT, s); }, []);
  if (on === null) return null;
  return (
    <p className="history-switch small">
      <label><input type="checkbox" checked={on} onChange={(e) => { setHistoryOn(e.target.checked); toast(e.target.checked ? "Recent searches will be kept on this device" : "Recent searches deleted and no longer kept", "info"); }} />
        {" "}Keep my recent searches on this device (shown under the search box). Off by default; turning it off deletes them.</label>
    </p>
  );
}

export function SavedExport() {
  const all = () => ({ exported: new Date().toISOString().slice(0, 10), note: "Kept in one browser; made on this device.",
    questions: readWatchedForExport(), saved: readSaved() });
  const rows = () => [
    ...readWatchedForExport().map((w) => ({ type: "question", name: w.qid, ref: w.qid, library: "", saved_on: w.since, link: `/q/${w.qid}/` })),
    ...readSaved().map((x) => ({ type: x.type, name: x.name ?? x.title, ref: x.ref, library: x.lib ?? "", saved_on: x.at,
      link: x.type === "paper" ? `/paper/${x.ref}/` : "" })),
  ];
  return (
    <p className="export-row">
      <button type="button" className="btn" data-act="exported" onClick={() => download("researchmap-saved.json", JSON.stringify(all(), null, 2), "application/json")}>Export JSON</button>
      <button type="button" className="btn" data-act="exported" onClick={() => { const r = rows(); if (!r.length) { toast("Nothing saved to export", "info"); return; } download("researchmap-saved.csv", toCSV(r), "text/csv"); }}>Export CSV</button>
      <span className="small muted">Files are made in your browser; nothing is uploaded.</span>
    </p>
  );
}

export function ClearSavedItems() {
  return <HoldButton label="Hold to clear saved papers and searches" doneLabel="Saved papers and searches cleared" onConfirm={clearAllSaved} />;
}

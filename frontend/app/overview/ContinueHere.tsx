"use client";
// "Continue where you left off": the last library chosen, recent searches and what is saved, all read from this
// browser (lib/saved.ts, lib/watch.ts). Nothing is sent; with nothing kept, it says how to start.
import Link from "next/link";
import { useEffect, useState } from "react";
import { readSaved, readHistory, SAVED_EVENT, type SavedItem, type HistoryItem } from "../../lib/saved";
import { readWatched, WATCH_EVENT } from "../../lib/watch";
import { LIBRARY_KEY } from "../../lib/storage";
import RunSearch from "../components/RunSearch";
import { icon, P } from "../components/navItems";

export default function ContinueHere() {
  const [st, setSt] = useState<{ lib: string | null; recent: HistoryItem[]; saved: SavedItem[]; watched: number } | null>(null);
  useEffect(() => {
    const sync = () => {
      let lib: string | null = null; try { lib = localStorage.getItem(LIBRARY_KEY); } catch { lib = null; }
      setSt({ lib, recent: readHistory().slice(0, 3), saved: readSaved().slice(0, 3), watched: Object.keys(readWatched()).length });
    };
    sync();
    for (const ev of [SAVED_EVENT, WATCH_EVENT]) addEventListener(ev, sync);
    return () => { for (const ev of [SAVED_EVENT, WATCH_EVENT]) removeEventListener(ev, sync); };
  }, []);
  if (!st) return <div className="card-grid" aria-busy="true"><div className="card skel-block" style={{ minHeight: 120 }} /></div>;
  const empty = !st.lib && !st.recent.length && !st.saved.length && !st.watched;
  if (empty) {
    return (
      <div className="ov-empty">
        <span className="cap-ic">{icon(P.saved, 20)}</span>
        <div><strong>Nothing to pick up yet</strong>
          <p>Searches you save, papers and questions you keep appear here next time. Kept in this browser only.</p></div>
        <Link prefetch={false} className="btn" href="/library/">Start with a library</Link>
      </div>
    );
  }
  return (
    <div className="card-grid">
      {st.lib && <Link prefetch={false} className="card" href={`/library/${st.lib}/`}><span className="card-h">Your library</span><span className="small muted">Open the library you chose last: {st.lib.replace(/-/g, " ")}</span></Link>}
      {st.recent.length > 0 && (
        <div className="card"><span className="card-h">Recent searches</span>
          <ul className="ov-mini">{st.recent.map((h) => <li key={h.q + h.at}><RunSearch q={h.q} lib={h.lib}>{h.q}</RunSearch></li>)}</ul></div>
      )}
      {(st.saved.length > 0 || st.watched > 0) && (
        <div className="card"><span className="card-h">Saved</span>
          <ul className="ov-mini">{st.saved.map((x) => <li key={x.id}>{x.type === "paper" ? <Link prefetch={false} href={`/paper/${x.ref}/`}>{x.name ?? x.title}</Link> : <RunSearch q={x.title} lib={x.lib}>{x.name ?? x.title}</RunSearch>}</li>)}</ul>
          <p className="small"><Link prefetch={false} href="/saved/">{st.watched ? `${st.watched} watched ${st.watched === 1 ? "question" : "questions"} and more` : "Everything saved"}</Link></p></div>
      )}
    </div>
  );
}

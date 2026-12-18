"use client";
// Recent searches (the last few, kept only in this browser, clearable in one press) and "Save this search". Nothing here
// is sent anywhere, and the search text never goes into the address (lib/urlstate.ts).
import { useEffect, useState } from "react";
import { readHistory, clearHistory, isSaved, toggleSaved, SAVED_EVENT, type HistoryItem } from "../../lib/saved";
import { toast } from "../../lib/toast";

export function RecentSearches({ lib, onPick }: { lib?: string; onPick: (q: string) => void }) {
  const [items, setItems] = useState<HistoryItem[]>([]);
  useEffect(() => {
    const sync = () => setItems(readHistory().filter((h) => !lib || !h.lib || h.lib === lib).slice(0, 4));
    sync(); addEventListener(SAVED_EVENT, sync); return () => removeEventListener(SAVED_EVENT, sync);
  }, [lib]);
  if (!items.length) return null;
  return (
    <div className="examples recent">
      <span className="label">Recent</span>
      {items.map((h) => <button key={h.q + h.at} type="button" className="example-chip" onClick={() => onPick(h.q)}>{h.q}</button>)}
      <button type="button" className="text-btn small recent-clear" onClick={() => { clearHistory(); toast("Recent searches cleared from this browser", "info"); }}>
        Clear</button>
    </div>
  );
}

export function SaveSearch({ q, lib, libName }: { q: string; lib?: string; libName?: string }) {
  const ref = `${lib ?? ""}|${q.trim().toLowerCase()}`;
  const [on, setOn] = useState(false);
  useEffect(() => {
    const sync = () => setOn(isSaved("search", ref));
    sync(); addEventListener(SAVED_EVENT, sync); return () => removeEventListener(SAVED_EVENT, sync);
  }, [ref]);
  if (!q.trim()) return null;
  return (
    <button type="button" className="btn btn-quiet save-search" aria-pressed={on} data-done={on || undefined}
            onClick={() => { const now = toggleSaved({ type: "search", ref, title: q.trim(), lib }); toast(now ? "Search saved on this device" : "Search removed from Saved", "info"); }}>
      {on ? "Saved" : "Save this search"}{libName && !on ? <span className="sr-only"> in {libName}</span> : null}
    </button>
  );
}

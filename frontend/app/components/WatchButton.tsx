"use client";
import { useEffect, useState } from "react";
import { isWatched, toggleWatch, WATCH_EVENT } from "../../lib/watch";
import { toast } from "../../lib/toast";

/** "Watch" -> "Watching" (stays pressed). Kept in this browser only. */
export default function WatchButton({ qid, primary = true }: { qid: string; primary?: boolean }) {
  const [on, setOn] = useState(false);
  useEffect(() => {
    const sync = () => setOn(isWatched(qid));
    sync();
    window.addEventListener(WATCH_EVENT, sync);
    return () => window.removeEventListener(WATCH_EVENT, sync);
  }, [qid]);
  return (
    <button type="button" className={`btn ${primary ? "btn-primary" : "btn-quiet"}`} aria-pressed={on}
            onClick={() => { const now = toggleWatch(qid); setOn(now); toast(now ? "Watching. Kept in this browser; nothing is sent." : "No longer watching."); }} title="Kept in this browser. Nothing is sent.">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"
           strokeLinejoin="round" aria-hidden="true"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12Z" /><circle cx="12" cy="12" r="3" /></svg>
      {on ? "Watching" : "Watch"}
    </button>
  );
}

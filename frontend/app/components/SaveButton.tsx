"use client";
// Save a paper on this device (lib/saved.ts). The icon swaps and the button flashes once in the accent when it saves.
import { useEffect, useState } from "react";
import { isSaved, toggleSaved, SAVED_EVENT, type SavedItem } from "../../lib/saved";
import { toast } from "../../lib/toast";

export default function SaveButton({ type, id, title, lib }: { type: SavedItem["type"]; id: string; title: string; lib?: string }) {
  const [on, setOn] = useState(false);
  useEffect(() => {
    const sync = () => setOn(isSaved(type, id));
    sync(); addEventListener(SAVED_EVENT, sync); return () => removeEventListener(SAVED_EVENT, sync);
  }, [type, id]);
  return (
    <button type="button" className="btn btn-quiet save-btn" aria-pressed={on} data-done={on || undefined}
            onClick={() => { const now = toggleSaved({ type, ref: id, title, lib }); toast(now ? "Saved on this device" : "Removed from Saved", "info"); }}>
      <svg width="16" height="16" viewBox="0 0 24 24" fill={on ? "currentColor" : "none"} stroke="currentColor" strokeWidth="1.9" strokeLinejoin="round" aria-hidden="true"><path d="M6 3h12v18l-6-4-6 4z" /></svg>
      {on ? "Saved" : "Save"}
    </button>
  );
}

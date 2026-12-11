// State that belongs in the address bar: the library (?lib=), filters, the selected mark and the open tab.
// Everything except the search text itself: that stays out of the URL on purpose (the site promises searches never
// leave the browser, and tools/qa/query_privacy.py enforces it). The search text is restored on Back/Forward from the
// tab's own history state instead (lib/searchState.ts).
//
// Parameters live in the fragment (#mark=QXXXX&f=disagree): a fragment is never sent to a server, never in a Referer
// header and never in page-view analytics, and a copied link still shows exactly what you see.

export function hashParams(): URLSearchParams {
  if (typeof location === "undefined") return new URLSearchParams();
  return new URLSearchParams(location.hash.replace(/^#/, ""));
}
export function hashGet(key: string): string | null { return hashParams().get(key); }

/** Set or clear one fragment parameter. `push` adds a history entry (Back undoes it); default replaces the entry. */
export function hashSet(key: string, value: string | null, { push = false }: { push?: boolean } = {}): void {
  const p = hashParams();
  if (value == null || value === "") p.delete(key); else p.set(key, value);
  // The app never writes the search text into the address. A "#q=" can only be in the address for the moment between
  // opening a copied link and the restore stripping it (lib/shareLink.ts); any URL this function builds drops it, so a
  // filter click in that window cannot put it into a history entry.
  p.delete("q");
  const s = p.toString();
  const url = location.pathname + location.search + (s ? "#" + s : "");
  try {
    if (push) history.pushState(history.state, "", url); else history.replaceState(history.state, "", url);
  } catch { /* sandboxed: the state stays in memory only */ }
  window.dispatchEvent(new Event("researchmap:hash"));
}

import { useEffect, useState } from "react";
/** One fragment parameter as React state; follows Back/Forward and manual edits. */
export function useHashParam(key: string): [string | null, (v: string | null, o?: { push?: boolean }) => void] {
  const [v, setV] = useState<string | null>(null);
  useEffect(() => {
    const read = () => setV(hashGet(key));
    read();
    window.addEventListener("popstate", read);
    window.addEventListener("hashchange", read);
    window.addEventListener("researchmap:hash", read);
    return () => { window.removeEventListener("popstate", read); window.removeEventListener("hashchange", read);
                   window.removeEventListener("researchmap:hash", read); };
  }, [key]);
  return [v, (next, o) => hashSet(key, next, o)];
}

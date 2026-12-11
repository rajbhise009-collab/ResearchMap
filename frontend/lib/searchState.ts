// Back and Forward must bring a search back. The search text is NOT in the address (the site promises searches never
// leave the browser; tools/qa/query_privacy.py enforces it), so it is kept for this tab only, in sessionStorage, and used
// once when you come back to the page by Back or Forward. Filters and the selected mark are in the URL (lib/urlstate.ts).
const KEY = "rm.search.restore";
const FRESH_MS = 30 * 60_000;
type W = Window & { __rmPopAt?: number };

export function saveForBack(q: string, lib: string | null): void {
  try { sessionStorage.setItem(KEY, JSON.stringify({ q, lib, y: window.scrollY, t: Date.now() })); } catch { /* blocked: Back opens an empty box */ }
}
/** True for a few seconds after a Back or Forward (ClientNav records popstate). */
export function justTraversed(withinMs = 6000): boolean {
  return Date.now() - ((window as W).__rmPopAt ?? 0) < withinMs;
}
export function peekForBack(): { q: string; lib: string | null; y: number } | null {
  try {
    const r = JSON.parse(sessionStorage.getItem(KEY) || "null");
    if (!r || typeof r.q !== "string" || Date.now() - r.t > FRESH_MS) return null;
    return r;
  } catch { return null; }
}
export function clearForBack(): void { try { sessionStorage.removeItem(KEY); } catch { /* nothing to clear */ } }

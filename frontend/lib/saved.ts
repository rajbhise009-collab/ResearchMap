// Saved papers and searches, and recent searches, kept in this browser's local storage only (never sent; /privacy/).
// Saved questions keep their own older store (lib/watch.ts, "Watch") so nothing a visitor saved before is lost.
export const SAVED_KEY = "rm.saved.v1";
export const HISTORY_KEY = "rm.search.history.v1";
export const SAVED_EVENT = "researchmap:saved";

export interface SavedItem { id: string; type: "paper" | "search"; ref: string; title: string; name?: string; lib?: string; at: string }
export interface HistoryItem { q: string; lib?: string; at: string }

function get<T>(key: string, fallback: T): T {
  try { const v = localStorage.getItem(key); return v ? (JSON.parse(v) as T) : fallback; } catch { return fallback; }
}
function put(key: string, v: unknown) {
  try { localStorage.setItem(key, JSON.stringify(v)); } catch { /* storage blocked: the site works without it */ }
  window.dispatchEvent(new Event(SAVED_EVENT));
}
const today = () => new Date().toISOString().slice(0, 10);

export function readSaved(): SavedItem[] { return get<SavedItem[]>(SAVED_KEY, []); }
export function isSaved(type: SavedItem["type"], ref: string): boolean { return readSaved().some((x) => x.type === type && x.ref === ref); }
export function toggleSaved(item: Omit<SavedItem, "id" | "at">): boolean {
  const all = readSaved();
  const i = all.findIndex((x) => x.type === item.type && x.ref === item.ref);
  if (i >= 0) { all.splice(i, 1); put(SAVED_KEY, all); return false; }
  all.unshift({ ...item, id: `${item.type}:${item.ref}`, at: today() });
  put(SAVED_KEY, all); return true;
}
export function renameSaved(id: string, name: string) {
  put(SAVED_KEY, readSaved().map((x) => (x.id === id ? { ...x, name: name.trim() || undefined } : x)));
}
export function removeSaved(id: string) { put(SAVED_KEY, readSaved().filter((x) => x.id !== id)); }
export function clearAllSaved() { put(SAVED_KEY, []); }

// Recent searches are kept only after the reader turns them on (Saved page): until then no search text is stored
// anywhere (tools/qa/query_privacy.py checks that). The switch itself holds no search text.
export const HISTORY_ON_KEY = "rm.search.history.on";
export function historyOn(): boolean { try { return localStorage.getItem(HISTORY_ON_KEY) === "1"; } catch { return false; } }
export function setHistoryOn(on: boolean) {
  try { if (on) localStorage.setItem(HISTORY_ON_KEY, "1"); else { localStorage.removeItem(HISTORY_ON_KEY); localStorage.removeItem(HISTORY_KEY); } } catch { /* blocked */ }
  window.dispatchEvent(new Event(SAVED_EVENT));
}
export function readHistory(): HistoryItem[] { return historyOn() ? get<HistoryItem[]>(HISTORY_KEY, []) : []; }
export function pushHistory(q: string, lib?: string) {
  if (!historyOn()) return;
  const t = q.trim(); if (t.length < 2) return;
  const rest = readHistory().filter((h) => !(h.q.toLowerCase() === t.toLowerCase() && h.lib === lib));
  put(HISTORY_KEY, [{ q: t, lib, at: today() }, ...rest].slice(0, 10));
}
export function clearHistory() { put(HISTORY_KEY, []); }

/** A file made in the browser (nothing is uploaded). */
export function download(name: string, text: string, type: string) {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = Object.assign(document.createElement("a"), { href: url, download: name });
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
export function toCSV(rows: Array<Record<string, unknown>>): string {
  if (!rows.length) return "";
  const cols = Object.keys(rows[0]);
  // a cell that starts with = + - @ is prefixed with ' so a spreadsheet shows it as text, never runs it
  const esc = (v: unknown) => { let s = v == null ? "" : String(v); if (/^[=+\-@\t\r]/.test(s)) s = "'" + s; return /[",\r\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
  return [cols.map(esc).join(","), ...rows.map((r) => cols.map((c) => esc(r[c])).join(","))].join("\n") + "\n";
}

/** Saved questions (lib/watch.ts store) as rows, for the export. */
export function readWatchedForExport(): Array<{ qid: string; since: string }> {
  return Object.entries(get<Record<string, { since: string }>>("rm.watch.v1", {})).map(([qid, v]) => ({ qid, since: v.since }));
}

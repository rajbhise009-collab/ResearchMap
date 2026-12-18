// Everything this site keeps in this browser, in one list, so the Saved page can show it and clear it. Nothing
// here is ever sent anywhere (see /privacy/). Each entry: the storage key, what it is, and how to read it for a person.
import { LIBRARY_KEY } from "./storage";
import { WATCH_KEY, WATCH_EVENT } from "./watch";
import { THEME_KEY } from "./theme";
import { SAVED_KEY, HISTORY_KEY, HISTORY_ON_KEY, SAVED_EVENT } from "./saved";

export interface Kept { key: string; what: string; value: string | null }

function read(key: string): string | null {
  try { return localStorage.getItem(key); } catch { return null; }
}

export function keptInThisBrowser(): Kept[] {
  let watched = 0;
  try { watched = Object.keys(JSON.parse(read(WATCH_KEY) ?? "{}")).length; } catch { watched = 0; }
  const lib = read(LIBRARY_KEY), theme = read(THEME_KEY);
  const count = (k: string) => { try { return (JSON.parse(read(k) ?? "[]") as unknown[]).length; } catch { return 0; } };
  const saved = count(SAVED_KEY), recent = count(HISTORY_KEY);
  return [
    { key: SAVED_KEY, what: "Saved papers and searches", value: saved ? `${saved} saved` : null },
    { key: HISTORY_KEY, what: "Recent searches", value: recent ? `${recent} kept` : null },
    { key: WATCH_KEY, what: "Saved questions (Watch)", value: watched ? `${watched} saved` : null },
    { key: LIBRARY_KEY, what: "The library you chose last", value: lib },
    { key: THEME_KEY, what: "Your theme choice", value: theme },
  ];
}

/** Clear only saved questions. */
export function clearSaved(): void {
  try { localStorage.removeItem(WATCH_KEY); } catch { /* unavailable */ }
  window.dispatchEvent(new Event(WATCH_EVENT));
}

/** Clear everything this site keeps here: saved questions, the remembered library, the theme choice, and this tab's
 *  search back-state. */
export function clearEverything(): void {
  for (const k of [WATCH_KEY, LIBRARY_KEY, THEME_KEY, SAVED_KEY, HISTORY_KEY, HISTORY_ON_KEY]) { try { localStorage.removeItem(k); } catch { /* unavailable */ } }
  window.dispatchEvent(new Event(SAVED_EVENT));
  try { sessionStorage.clear(); } catch { /* unavailable */ }
  document.documentElement.removeAttribute("data-theme");
  window.dispatchEvent(new Event(WATCH_EVENT));
  window.dispatchEvent(new Event("researchmap:theme"));
}

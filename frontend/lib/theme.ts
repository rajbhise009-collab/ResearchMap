// Light (survey paper) or dark (map room). The visitor's system setting is
// the default; a manual choice is kept in this browser only (localStorage)
// and stamped on <html data-theme> before paint by THEME_BOOT, so a saved
// choice never flashes. "system" removes the attribute.
export const THEME_KEY = "rm.theme";
export type ThemeChoice = "light" | "dark" | "system";

/** Inline script, runs in <head> before first paint. ?theme= still wins (QA and screenshots). */
export const THEME_BOOT =
  `document.documentElement.setAttribute('data-js','');` +
  `try{var q=new URLSearchParams(location.search).get('theme');` +
  `var t=(q==='light'||q==='dark')?q:localStorage.getItem('${THEME_KEY}');` +
  `if(t==='light'||t==='dark')document.documentElement.setAttribute('data-theme',t)}catch(e){}` +
  // An opened "Copy link to this search" (#q=...): take q out of the address bar HERE, synchronously, before any
  // script of the app can read it or record a history entry with it (the async prefetch.js and lib/shareLink.ts do
  // the same; all three are idempotent). The text waits in window.__rmLinkQ for the app.
  `try{if(/(^|[#&])q=/.test(location.hash)){var p=new URLSearchParams(location.hash.replace(/^#/,''));` +
  `window.__rmLinkQ=p.get('q')||'';p.delete('q');var r=p.toString();` +
  `history.replaceState(history.state,'',location.pathname+location.search+(r?'#'+r:''))}}catch(e){}`;

export function systemTheme(): "light" | "dark" {
  return typeof matchMedia === "function" && matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}
/** The theme on screen now. */
export function currentTheme(): "light" | "dark" {
  const a = document.documentElement.getAttribute("data-theme");
  return a === "light" || a === "dark" ? a : systemTheme();
}
export function setTheme(choice: ThemeChoice) {
  const root = document.documentElement;
  try {
    if (choice === "system") { localStorage.removeItem(THEME_KEY); root.removeAttribute("data-theme"); }
    else { localStorage.setItem(THEME_KEY, choice); root.setAttribute("data-theme", choice); }
  } catch { /* private mode: the choice lasts for this page only */
    if (choice === "system") root.removeAttribute("data-theme"); else root.setAttribute("data-theme", choice);
  }
  window.dispatchEvent(new Event("researchmap:theme"));
}
export function toggleTheme() { setTheme(currentTheme() === "dark" ? "light" : "dark"); }

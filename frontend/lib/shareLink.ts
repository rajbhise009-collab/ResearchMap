// Opt-in shareable searches that keep the standing promise: the search text is never in the address bar, a request,
// a Referer or analytics (tools/qa/query_privacy.py enforces it).
//
// The only place the text can appear is the TEXT THE VISITOR COPIES with the "Copy link to this search" button:
//     <origin>/?lib=<library>#q=<query>[&f=<filter>]
// It goes after the #, because a fragment is never sent to a server, never in a Referer header and never in
// page-view analytics. The app never writes it to the address bar itself.
//
// Opening such a link restores the search in the browser (takeLinkQuery), and q is removed from the address bar
// at once with history.replaceState, keeping ?lib= and the other fragment parameters (f). A fragment is not
// transmitted, but the address bar must not keep the query: it would be copied from there, bookmarked, shown in
// the history list and picked up by anything that reads location.href (browser extensions, in-page scripts such
// as the analytics script). public/prefetch.js does the same strip before the app starts, and stashes the text in
// memory (window.__rmLinkQ) for the app; whichever runs first wins, and both are idempotent.
//
// An old ?q= (query string) link is NOT read, as before: only the fragment parameter q is.

import { cleanQuery } from "./query";
import { asset } from "./basePath";

type W = Window & { __rmLinkQ?: string };

/** The link to copy: the query only after the #. `filter` is the results filter (f), or null for "all". */
export function buildSearchLink(query: string, lib: string | null, filter: string | null): string {
  const search = lib ? `?lib=${encodeURIComponent(lib)}` : "";
  const frag = `q=${encodeURIComponent(cleanQuery(query))}` + (filter ? `&f=${encodeURIComponent(filter)}` : "");
  return `${location.origin}${asset("/")}${search}#${frag}`;
}

/** Remove fragment parameter q from the address bar (keeping the rest) and return its decoded value. */
function stripQ(): string {
  if (typeof location === "undefined") return "";
  const p = new URLSearchParams(location.hash.replace(/^#/, ""));
  if (!p.has("q")) return "";
  const q = p.get("q") ?? "";
  p.delete("q");
  const rest = p.toString();
  try {
    history.replaceState(history.state, "", location.pathname + location.search + (rest ? "#" + rest : ""));
  } catch { /* sandboxed: nothing more can be done */ }
  try { window.dispatchEvent(new Event("researchmap:hash")); } catch { /* no window */ }
  return q;
}

/** The query of an opened search link, read once; q is gone from the address bar when this returns. "" if none. */
export function takeLinkQuery(): string {
  const w = window as W;
  const early = w.__rmLinkQ || "";
  w.__rmLinkQ = "";
  const q = stripQ() || early;
  return cleanQuery(q);
}

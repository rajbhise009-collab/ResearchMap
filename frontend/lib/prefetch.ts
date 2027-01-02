// One request for the library manifest per page, and the search index
// started before the app's JavaScript has loaded.
//
// app/layout.tsx loads a tiny static script, public/prefetch.js, async from
// <head>. It
// starts fetching /data/libraries.json at once on the pages that use it as they open and, on the home page only and
// just after the first paint (so it never competes with the page's own CSS),
// the search-index.json of the library named in the address (?lib=) at low
// priority; without one, search covers every library and starts on first use. Both are
// same-origin static files; nothing about the visitor or any query is sent.
// The app then reuses those requests instead of starting its own after
// hydration, which is what made the first search wait.

import { asset } from "./basePath";
import type { LibrariesManifest, SearchIndex } from "./types";

type W = Window & {
  __rmLibs?: Promise<LibrariesManifest | null>;
  __rmIndex?: Promise<SearchIndex | null> | null;
  __rmIndexPath?: string;
};

let libs: Promise<LibrariesManifest | null> | null = null;

/** The library manifest, fetched once per page (shared by every caller). */
export function getLibraries(): Promise<LibrariesManifest | null> {
  if (libs) return libs;
  const w = window as W;
  libs = w.__rmLibs ?? fetch(asset("/data/libraries.json"))
    .then((r) => (r.ok ? r.json() : null))
    .catch(() => null);
  return libs;
}

/** The search index the head script already started for `snapshotPath`,
 *  or null (then the caller fetches it). Handed out once. */
export function takeIndexPrefetch(snapshotPath: string): Promise<SearchIndex | null> | null {
  const w = window as W;
  if (w.__rmIndex && w.__rmIndexPath === snapshotPath) {
    const p = w.__rmIndex;
    w.__rmIndex = null;
    return p;
  }
  return null;
}

/** A question typed and submitted before the app took over the page: the
 *  head script stops the browser's own form submit (which would reload the
 *  page and lose the text) and keeps the text here, in memory only. */
export function takeEarlyQuery(): string {
  const w = window as W & { __rmEarly?: string; __rmHydrated?: boolean };
  w.__rmHydrated = true;
  const q = w.__rmEarly || "";
  w.__rmEarly = "";
  return q;
}

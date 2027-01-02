"use client";
// Library selector + client-side library-scoping hook.
//
// The static export renders LLM-cal at build time. To let a reader pick
// a different library without a full backend, we mirror the selection
// in the URL (?lib=<slug>) — client components re-fetch that library's
// snapshot at runtime. A hard reload switches the pre-rendered server
// content too, so the header/nav stays consistent.
//
// The switcher itself is a plain <select>: no dropdown library, no
// runtime CSS-in-JS, works keyboard-first.

import { useEffect, useMemo, useState, useCallback } from "react";
import { getLibraries } from "../../lib/prefetch";
import type { LibrariesManifest, LibraryManifest } from "../../lib/types";
import { storageGet, storageSet, LIBRARY_KEY } from "../../lib/storage";
import { LIBRARY_EVENT, heroLibrary } from "../../lib/activeLibrary";
import MenuSelect from "./MenuSelect";

const LS_KEY = LIBRARY_KEY;

/** `on` false: this page does not need the list, so it is not asked for. */
export function useLibraries(on = true): LibrariesManifest | null {
  const [m, setM] = useState<LibrariesManifest | null>(null);
  useEffect(() => {
    if (!on) return;
    let live = true;
    // One shared request per page (lib/prefetch.ts); the manifest is
    // optional — old deploys have none.
    getLibraries().then((j) => { if (live && j) setM(j); });
    return () => { live = false; };
  }, [on]);
  return m;
}

/** Read the currently-active library from the URL (?lib=…), fall back
 *  to the default. Client-only. */
export function useCurrentLibrary(libraries: LibrariesManifest | null): LibraryManifest | null {
  const [slug, setSlug] = useState<string | null>(null);
  useEffect(() => {
    if (typeof window === "undefined") return;
    const url = new URLSearchParams(window.location.search).get("lib");
    if (url) { setSlug(url); return; }
    const remembered = storageGet(LS_KEY);
    if (remembered) { setSlug(remembered); return; }
    setSlug(heroLibrary() ?? libraries?.default_slug ?? null);
  }, [libraries]);
  // A deep link may switch library after load (lib/activeLibrary.ts).
  useEffect(() => {
    const on = (e: Event) => {
      const next = (e as CustomEvent<{ slug: string }>).detail?.slug;
      if (next) setSlug(next);
    };
    window.addEventListener(LIBRARY_EVENT, on);
    return () => window.removeEventListener(LIBRARY_EVENT, on);
  }, []);
  return useMemo(() => {
    if (!libraries || !slug) return libraries?.libraries[0] ?? null;
    return libraries.libraries.find((l) => l.slug === slug) ?? libraries.libraries[0];
  }, [libraries, slug]);
}

/** URL for the given library — preserves whatever path the user is on
 *  and updates ?lib=. `null` clears the param. */
function libraryUrl(slug: string | null): string {
  if (typeof window === "undefined") return "/";
  const url = new URL(window.location.href);
  if (slug) url.searchParams.set("lib", slug);
  else url.searchParams.delete("lib");
  return url.pathname + url.search + url.hash;
}

export function LibrarySwitcher() {
  const libraries = useLibraries();
  const current = useCurrentLibrary(libraries);
  const onChange = useCallback((s: string) => {
    storageSet(LS_KEY, s);
    // A client navigation, not a reload (a reload cost up to 7 s on a cold edge): the address changes in place, and
    // every client section that reads the library (useLibraryData, the search, this switcher) hears the event and
    // reads the new library's data. The static HTML is the same for every ?lib=, so nothing server-made goes stale.
    window.history.pushState(window.history.state, "", libraryUrl(s));
    window.dispatchEvent(new CustomEvent(LIBRARY_EVENT, { detail: { slug: s } }));
    // a cross-fade of the page body marks the change (opacity, a 3 px blur, a small rise; none under reduced motion)
    const main = document.querySelector("main");
    if (main && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
      main.animate([{ opacity: 0.35, filter: "blur(3px)", transform: "translateY(6px)" }, { opacity: 1, filter: "blur(0)", transform: "none" }],
                   { duration: 480, easing: "cubic-bezier(0.22, 1, 0.36, 1)" });
    }
  }, []);

  if (!libraries || libraries.libraries.length < 2) return null;
  return (
    <div className="lib-switcher">
      <span className="lib-switcher-label" aria-hidden="true">Library:</span>
      <MenuSelect label="Library to browse" value={current?.slug ?? libraries.default_slug} onChange={onChange}
                  options={libraries.libraries.map((l) => ({ value: l.slug, label: l.name, hint: `${l.n_papers} papers` }))} />
    </div>
  );
}

export function LibraryBadge() {
  const libraries = useLibraries();
  const current = useCurrentLibrary(libraries);
  if (!current || !libraries) return null;
  return (
    <span className="lib-badge" title={current.blurb}>
      {current.name}
      <span className="lib-badge-count"> · {current.n_papers} papers</span>
    </span>
  );
}

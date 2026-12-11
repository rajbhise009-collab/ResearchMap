"use client";
// The library pills along the bottom of the hero: the terrain cross-fades into the next library's
// (a 400 ms view transition, skipped under reduced motion). The first map is server-rendered; the
// others are fetched when a pill is pressed. Nothing about the visitor is sent.
import { useEffect, useRef, useState } from "react";
import { createPortal, flushSync } from "react-dom";
import dynamic from "next/dynamic";
const Terrain = dynamic(() => import("./Terrain"), { ssr: false });
import type { TerrainData } from "../../lib/terrain";
import { asset } from "../../lib/basePath";
import { storageSet, LIBRARY_KEY } from "../../lib/storage";
import { useLibraries, useCurrentLibrary } from "./LibrarySwitcher";
import { LIBRARY_EVENT } from "../../lib/activeLibrary";

export default function HeroPills({ libs, active }: { libs: Array<{ slug: string; short: string; papers: number }>; active: string }) {
  const [slug, setSlug] = useState(active);
  const [data, setData] = useState<TerrainData | null>(null);
  const [host, setHost] = useState<HTMLElement | null>(null);
  const cache = useRef(new Map<string, TerrainData>());
  useEffect(() => { setHost(document.getElementById("hero-terrain")); }, []);
  useEffect(() => { host?.toggleAttribute("data-swapped", slug !== active); }, [slug, active, host]);

  async function show(next: string) {
    if (next === slug) return;
    let d = cache.current.get(next) ?? null;
    if (!d && next !== active) {
      try { d = await fetch(asset(`/data/terrain/${next}.json`)).then((r) => (r.ok ? r.json() : null)); } catch { d = null; }
      if (!d) return;
      cache.current.set(next, d);
    }
    const swap = () => {
      setSlug(next); setData(next === active ? null : d);
      storageSet(LIBRARY_KEY, next);
      try {                                               // the library is in the address: a copied link shows what you see
        const u = new URL(location.href); u.searchParams.set("lib", next); history.replaceState(history.state, "", u.pathname + u.search + u.hash);
      } catch { /* sandboxed */ }
      window.dispatchEvent(new CustomEvent(LIBRARY_EVENT, { detail: { slug: next } }));
    };
    const doc = document as Document & { startViewTransition?: (cb: () => void) => unknown };
    if (doc.startViewTransition && !matchMedia("(prefers-reduced-motion: reduce)").matches) doc.startViewTransition(() => flushSync(swap));
    else swap();
  }
  // The search follows the featured map until the visitor chooses a library (lib/activeLibrary.ts). A visitor who chose
  // one earlier keeps it; the caption then names both, so the first screen never leaves it unsaid.
  const searched = useCurrentLibrary(useLibraries());
  const name = libs.find((l) => l.slug === slug)?.short ?? "";
  return (
    <>
      <p className="hero-pills-cap" id="hero-pills-cap">
        {!searched || searched.slug === slug
          ? <>Map and search: <strong>{name}</strong>. Choose another:</>
          : <>Map: <strong>{name}</strong>. Search: <strong>{searched.name}</strong>. Choose a library to use for both:</>}
      </p>
      <div className="hero-pills" role="group" aria-labelledby="hero-pills-cap">
        {libs.map((l) => (
          <button key={l.slug} type="button" className="hero-pill lib-pill" aria-pressed={l.slug === slug} onClick={() => show(l.slug)}>
            {l.short} <span className="tnum">{l.papers}</span>
          </button>
        ))}
      </div>
      {host && data && createPortal(<Terrain data={data} theme="field" />, host)}
    </>
  );
}

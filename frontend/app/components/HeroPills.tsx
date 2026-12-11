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
import { storageGet, storageSet, LIBRARY_KEY } from "../../lib/storage";
import { LIBRARY_EVENT, libParam } from "../../lib/activeLibrary";

export default function HeroPills({ libs, active }: { libs: Array<{ slug: string; short: string; papers: number }>; active: string }) {
  const [slug, setSlug] = useState(active);
  const [data, setData] = useState<TerrainData | null>(null);
  const [host, setHost] = useState<HTMLElement | null>(null);
  const cache = useRef(new Map<string, TerrainData>());
  useEffect(() => { setHost(document.getElementById("hero-terrain")); }, []);
  useEffect(() => { host?.toggleAttribute("data-swapped", slug !== active); }, [slug, active, host]);

  async function show(next: string, quiet = false) {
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
    if (!quiet && doc.startViewTransition && !matchMedia("(prefers-reduced-motion: reduce)").matches) doc.startViewTransition(() => flushSync(swap));
    else swap();
  }
  // A visitor who already chose a library (?lib= or a remembered one) sees its map first, so the map, the search box and
  // the library card all name the same library. Everyone else sees the featured map and searches that library.
  useEffect(() => {
    const chosen = libParam() || storageGet(LIBRARY_KEY);
    if (chosen && chosen !== active && libs.some((l) => l.slug === chosen)) void show(chosen, true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  const name = libs.find((l) => l.slug === slug)?.short ?? "";
  return (
    <>
      <p className="hero-pills-cap" id="hero-pills-cap">Map and search: <strong>{name}</strong>. Choose another:</p>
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

"use client";
// The home page's map: library pills (one indicator glides between them) that redraw the map below. The first map is
// drawn at build time (server HTML, no JavaScript needed); another library's map is fetched when its pill is pressed
// and cross-fades in (opacity, a short blur and a slight scale, 480 ms; no View Transition, which is kept for the
// theme switch). The side card follows the chosen library. This does not change which library the search uses.
import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import Link from "next/link";
import dynamic from "next/dynamic";
import { resultsOnly, type TerrainData } from "../../lib/terrain";
import { asset } from "../../lib/basePath";
import Glide from "./Glide";
import Odometer from "./Odometer";
const Terrain = dynamic(() => import("./Terrain"), { ssr: false });

export interface MapLib { slug: string; name: string; short: string; papers: number; open: number; real: number; limits: number }

export default function HomeMapPills({ libs, active }: { libs: MapLib[]; active: string }) {
  const [slug, setSlug] = useState(active);
  const [data, setData] = useState<TerrainData | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [host, setHost] = useState<HTMLElement | null>(null);
  const cache = useRef(new Map<string, TerrainData>());
  useEffect(() => { setHost(document.getElementById("home-terrain")); }, []);
  useEffect(() => {
    const frame = host?.closest(".home-map-frame");
    frame?.toggleAttribute("data-swapped", slug !== active);
  }, [slug, active, host]);

  async function show(next: string) {
    if (next === slug || busy) return;
    let d = cache.current.get(next) ?? null;
    if (!d && next !== active) {
      setBusy(next);                                   // the pill shows it is working until the map arrives
      try { d = await fetch(asset(`/data/terrain/${next}.json`)).then((r) => (r.ok ? r.json() : null)).then((t) => t && resultsOnly(t)); } catch { d = null; }
      setBusy(null);
      if (!d) return;
      cache.current.set(next, d);
    }
    setSlug(next); setData(next === active ? null : d);
    if (host && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
      host.animate([{ opacity: 0.15, filter: "blur(6px)", transform: "scale(0.985)" },
                    { opacity: 1, filter: "blur(0)", transform: "none" }],
                   { duration: 480, easing: "cubic-bezier(0.22, 1, 0.36, 1)" });
    }
  }
  const lib = libs.find((l) => l.slug === slug) ?? libs[0];

  return (
    <>
      <div className="res-pills map-pills" role="group" aria-label="Show a library's map">
        <Glide />
        {libs.map((l) => (
          <button key={l.slug} type="button" className="res-pill" aria-pressed={l.slug === slug}
                  aria-busy={busy === l.slug || undefined} onClick={() => show(l.slug)}>
            {l.short} <span className="tnum">{l.papers}</span>
          </button>
        ))}
      </div>
      {host && data && createPortal(<Terrain data={data} theme="chart" crop />, host)}
      {lib && (
        <div className="map-side" key={lib.slug}>
          <p className="map-side-kind small muted">Now showing</p>
          <h3 className="map-side-h">{lib.name}</h3>
          <ul className="map-side-figs">
            <li><strong className="tnum"><Odometer value={lib.papers} /></strong> papers</li>
            <li><strong className="tnum"><Odometer value={lib.open} /></strong> open questions</li>
            <li><strong className="tnum"><Odometer value={lib.real} /></strong> disagreements</li>
            <li><strong className="tnum"><Odometer value={lib.limits} /></strong> recurring limits</li>
          </ul>
          <Link prefetch={false} className="btn btn-primary map-side-go" href={`/library/${lib.slug}/`}>Open the full map</Link>
        </div>
      )}
    </>
  );
}

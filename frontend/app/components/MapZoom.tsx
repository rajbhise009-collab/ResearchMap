"use client";
// Zoom buttons and a tooltip for a server-rendered map: the tooltip follows the mark you point at or focus,
// and links to its question record. Pure presentation; nothing is sent anywhere.
import { useRef, useState, type ReactNode } from "react";

interface Tip { label: string; href: string; x: number; y: number }

export default function MapZoom({ children }: { children: ReactNode }) {
  const [z, setZ] = useState(1);
  const [tip, setTip] = useState<Tip | null>(null);
  const box = useRef<HTMLDivElement>(null);
  const show = (el: Element | null) => {
    const a = el?.closest("a.mark") as SVGAElement | null;
    if (!a || !box.current) return;
    const r = a.getBoundingClientRect(), b = box.current.getBoundingClientRect();
    setTip({ label: a.getAttribute("aria-label") || "", href: a.getAttribute("href") || "#",
             x: Math.min(Math.max(r.left - b.left + r.width / 2, 12), b.width - 12), y: r.bottom - b.top });
  };
  return (
    <div className="mapzoom" ref={box}>
      <div className="mapzoom-ctl" role="group" aria-label="Zoom">
        <button type="button" aria-label="Zoom in" onClick={() => setZ((v) => Math.min(3, +(v + 0.5).toFixed(1)))}>+</button>
        <button type="button" aria-label="Zoom out" onClick={() => setZ((v) => Math.max(1, +(v - 0.5).toFixed(1)))}>−</button>
      </div>
      <div className="mapzoom-view" onMouseOver={(e) => show(e.target as Element)} onFocus={(e) => show(e.target as Element)}
           onMouseLeave={() => setTip(null)} style={{ ["--z" as string]: z }}>
        <div className="mapzoom-inner" style={{ transform: `scale(${z})` }}>{children}</div>
      </div>
      {tip && (
        <div className="maptip" role="status" style={{ left: tip.x, top: tip.y + 10 }}>
          <p>{tip.label}</p><a href={tip.href}>Open the question</a>
        </div>
      )}
    </div>
  );
}

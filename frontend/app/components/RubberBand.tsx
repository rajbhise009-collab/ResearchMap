"use client";
// Rubber band past the edge, for the horizontal scrollers only: the library pills and kind cards on phones, the
// matrix, wide tables and the map's pan view (SCROLLERS). Dragging a finger past the first or last item stretches the
// strip a little (a third of the drag, at most 56 px), and letting go springs it back (280 ms). Only a mostly
// sideways drag counts, so vertical page scrolling is never caught. The browser's own overscroll on these strips is
// switched off in motion.css so the two never stack. Touch only; reduced motion: none. One listener for the page.
import { useEffect } from "react";

const SCROLLERS = ".map-pills, .lmap-pills, .kind-list, .matrix-scroll, .mapzoom-view, .table-scroll, .plot-scroll";
const MAX = 56;

export default function RubberBand() {
  useEffect(() => {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    let el: HTMLElement | null = null, x0 = 0, y0 = 0, axis: "x" | "y" | null = null, pulled = 0;
    const start = (e: TouchEvent) => {
      const t = (e.target as Element | null)?.closest<HTMLElement>(SCROLLERS);
      if (!t || t.scrollWidth <= t.clientWidth + 1 || e.touches.length !== 1) { el = null; return; }
      el = t; x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; axis = null; pulled = 0;
    };
    const move = (e: TouchEvent) => {
      if (!el) return;
      const dx = e.touches[0].clientX - x0, dy = e.touches[0].clientY - y0;
      if (!axis) { if (Math.abs(dx) + Math.abs(dy) < 6) return; axis = Math.abs(dx) > Math.abs(dy) ? "x" : "y"; }
      if (axis !== "x") return;
      const atStart = el.scrollLeft <= 0, atEnd = el.scrollLeft + el.clientWidth >= el.scrollWidth - 1;
      const over = atStart && dx > 0 ? dx : atEnd && dx < 0 ? dx : 0;
      pulled = Math.sign(over) * Math.min(MAX, Math.abs(over) / 3);
      el.style.transform = pulled ? `translateX(${pulled}px)` : "";
    };
    const end = () => {
      if (el && pulled) {
        const from = pulled;
        el.style.transform = "";
        el.animate([{ transform: `translateX(${from}px)` }, { transform: "none" }],
                   { duration: 520, easing: "cubic-bezier(0.34, 1.32, 0.64, 1)" });
      }
      el = null; pulled = 0;
    };
    document.addEventListener("touchstart", start, { passive: true });
    document.addEventListener("touchmove", move, { passive: true });
    document.addEventListener("touchend", end, { passive: true });
    document.addEventListener("touchcancel", end, { passive: true });
    return () => {
      document.removeEventListener("touchstart", start);
      document.removeEventListener("touchmove", move);
      document.removeEventListener("touchend", end);
      document.removeEventListener("touchcancel", end);
    };
  }, []);
  return null;
}

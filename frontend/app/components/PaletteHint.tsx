"use client";
import { useEffect, useState } from "react";

/** Search expands from the icon: when the palette appears, it grows out of the button that opened it (a third of
 *  the way from the button, scaled from 0.86, 420 ms soft ease-out; transform, opacity and a short blur). Opened by keyboard it
 *  keeps its own rise. Reduced motion: no movement. */
function expandFrom(from: DOMRect) {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  let tries = 0;
  const look = () => {
    const box = document.querySelector<HTMLElement>(".cmdk");
    if (!box) { if (++tries < 40) requestAnimationFrame(look); return; }
    const b = box.getBoundingClientRect();
    const dx = (from.left + from.width / 2 - (b.left + b.width / 2)) / 2;
    const dy = (from.top + from.height / 2 - (b.top + b.height / 2)) / 2;
    box.animate([{ transform: `translate(${dx}px, ${dy}px) scale(0.86)`, opacity: 0, filter: "blur(2px)" },
                 { transform: "none", opacity: 1, filter: "blur(0)" }],
                { duration: 420, easing: "cubic-bezier(0.22, 1, 0.36, 1)" });
  };
  requestAnimationFrame(look);
}

// Keyboard-hint chip in the masthead — the affordance that teaches ⌘K
// exists. Separate export because RSC's client-manifest can't resolve the
// static-property pattern (`Palette.Hint = ...`) reliably across builds.
export function PaletteHint() {
  const [os, setOs] = useState<"mac" | "other">("mac");
  useEffect(() => {
    setOs(/Mac|iPhone|iPad|iPod/.test(navigator.userAgent) ? "mac" : "other");
  }, []);
  return (
    <button
      className="kbd-hint"
      onClick={(e) => {
        // The palette loads lazily; if it is not there yet it opens on arrival.
        (window as Window & { __rmOpenPalette?: boolean }).__rmOpenPalette = true;
        window.dispatchEvent(new Event("researchmap:open-palette"));
        expandFrom(e.currentTarget.getBoundingClientRect());
      }}
      aria-label="Open command palette"
    >
      <svg className="kbd-hint-icon" width="16" height="16" viewBox="0 0 24 24" fill="none"
           stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" aria-hidden>
        <circle cx="11" cy="11" r="7" /><line x1="16.4" y1="16.4" x2="21" y2="21" />
      </svg>
      <span className="kbd-hint-text">Quick search</span>
      <kbd>{os === "mac" ? "⌘" : "Ctrl"}</kbd>
      <kbd>K</kbd>
    </button>
  );
}

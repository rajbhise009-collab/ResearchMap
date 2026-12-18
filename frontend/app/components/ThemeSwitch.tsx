"use client";
import { useEffect, useState } from "react";
import { currentTheme, toggleTheme } from "../../lib/theme";
import { toast } from "../../lib/toast";

/** Dark mode wipe: the new theme is revealed by a circle growing from the switch (560 ms, eased in and out). This is the only View
 *  Transition on the site: it never runs on navigation (one on navigation once held every page for 4 s). Without
 *  support, or under reduced motion, the theme simply changes. */
function wipe(from: HTMLElement, change: () => void) {
  const doc = document as Document & { startViewTransition?: (cb: () => void) => { ready: Promise<void> } };
  if (!doc.startViewTransition || matchMedia("(prefers-reduced-motion: reduce)").matches) { change(); return; }
  const b = from.getBoundingClientRect();
  const x = b.left + b.width / 2, y = b.top + b.height / 2;
  const r = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
  const t = doc.startViewTransition(change);
  t.ready.then(() => {
    document.documentElement.animate({ clipPath: [`circle(0px at ${x}px ${y}px)`, `circle(${r}px at ${x}px ${y}px)`] },
      { duration: 560, easing: "cubic-bezier(0.65, 0, 0.35, 1)", pseudoElement: "::view-transition-new(root)" });
  }).catch(() => { /* skipped: the theme has changed anyway */ });
}

/** The manual light/dark switch in the nav. Pressed = dark. */
export default function ThemeSwitch() {
  const [dark, setDark] = useState(false);
  useEffect(() => {
    const sync = () => setDark(currentTheme() === "dark");
    sync();
    window.addEventListener("researchmap:theme", sync);
    const mq = matchMedia("(prefers-color-scheme: dark)");
    mq.addEventListener("change", sync);
    return () => { window.removeEventListener("researchmap:theme", sync); mq.removeEventListener("change", sync); };
  }, []);
  return (
    <button type="button" className="theme-switch" aria-pressed={dark} onClick={(e) => { wipe(e.currentTarget, toggleTheme); toast(currentTheme() === "dark" ? "Dark theme (map room)" : "Light theme (survey paper)", "info"); }}
            aria-label={dark ? "Dark theme on. Switch to light" : "Light theme on. Switch to dark"}
            title={dark ? "Switch to the light theme" : "Switch to the dark theme"}>
      <span className="swap" aria-hidden="true">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9"
             strokeLinecap="round" strokeLinejoin="round" data-off={dark ? undefined : ""}>
          <circle cx="12" cy="12" r="4" /><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6l1.4 1.4M17 17l1.4 1.4M5.6 18.4 7 17M17 7l1.4-1.4" />
        </svg>
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9"
             strokeLinecap="round" strokeLinejoin="round" data-off={dark ? "" : undefined}>
          <path d="M20 14.5A8.5 8.5 0 0 1 9.5 4 8.5 8.5 0 1 0 20 14.5Z" />
        </svg>
      </span>
    </button>
  );
}

"use client";
// A short cross-fade (about 200 ms) between pages, with the View Transitions API where the browser has it and the
// visitor has not asked for reduced motion. Anything else (new tab, modified click, download, other origin, the
// palette's own rows) is left to the browser. Adds no request: it only wraps the navigation Next already makes.
import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { hashSet } from "../../lib/urlstate";

export default function ClientNav() {
  const router = useRouter();
  useEffect(() => {
    const reduce = matchMedia("(prefers-reduced-motion: reduce)");
    /** Navigate with a short cross-fade; false when the browser or the visitor says no (the caller falls back). */
    const go = (href: string): boolean => {
      const doc = document as Document & { startViewTransition?: (cb: () => Promise<void>) => { finished: Promise<unknown> } };
      if (!doc.startViewTransition || reduce.matches) return false;
      const u = new URL(href, location.href);
      const root = document.documentElement;
      root.dataset.vt = "nav";
      const t = doc.startViewTransition(() => new Promise<void>((resolve) => {
        router.push(u.pathname + u.search + u.hash);
        const t0 = performance.now();
        const tick = () => {
          const dt = performance.now() - t0;
          if (location.pathname === u.pathname && dt > 40) requestAnimationFrame(() => requestAnimationFrame(() => resolve()));
          else if (dt > 1200) resolve();
          else requestAnimationFrame(tick);
        };
        tick();
      }));
      t.finished.finally(() => { delete root.dataset.vt; });
      return true;
    };
    (window as Window & { __rmGo?: (h: string) => boolean }).__rmGo = go;
    const onClick = (e: MouseEvent) => {
      if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      const a = (e.target as Element).closest("a[href]");
      if (!a || a.getAttribute("target") || a.hasAttribute("download") || a.closest(".cmdk-scrim, [data-no-vt]")) return;
      const raw = a.getAttribute("href") || "";
      if (!raw.startsWith("/") || raw.startsWith("//")) return;
      const u = new URL(raw, location.href);
      if (u.pathname === location.pathname && u.search === location.search) return;       // same page: a fragment
      // a list row of a map: remember the selection in the address first, so Back finds it highlighted
      const mk = a.getAttribute("data-mark");
      if (mk && document.querySelector(".mapx")) { if (a.closest("svg")) return; hashSet("mark", mk); }
      if (go(u.pathname + u.search + u.hash)) { e.preventDefault(); e.stopPropagation(); }
    };
    const pop = () => { (window as Window & { __rmPopAt?: number }).__rmPopAt = Date.now(); };
    window.addEventListener("popstate", pop, true);
    document.addEventListener("click", onClick, true);
    return () => { delete (window as Window & { __rmGo?: unknown }).__rmGo; document.removeEventListener("click", onClick, true); window.removeEventListener("popstate", pop, true); };
  }, [router]);
  return null;
}

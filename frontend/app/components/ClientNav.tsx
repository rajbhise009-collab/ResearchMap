"use client";
// Instant feedback for navigation. A click on an internal link marks the page as "going somewhere" at once
// (html[data-nav="pending"]: after 150 ms a progress bar at the top; nothing dims), and Next makes the navigation as usual.
// There is deliberately no page transition: View Transitions hold the screen on the old page until the new one is
// ready and, in practice, left every click waiting several seconds (and some clicks looking dead).
import { useEffect, useRef } from "react";
import { usePathname, useRouter } from "next/navigation";
import { hashSet } from "../../lib/urlstate";
import { isWholePage, wholePageUrl } from "../../lib/wholePages";

export default function ClientNav() {
  const router = useRouter();
  const pathname = usePathname();

  // The new page has arrived: "pending" becomes "" (globals.css: the new page settles in, from near full opacity).
  // The first load stays plain. Only this effect changes the flag on arrival (Nav.tsx used to as well, and the two
  // raced, so the entry sometimes never ran).
  const firstPath = useRef(true);
  const lastPath = useRef<string | null>(null);
  useEffect(() => {
    const root = document.documentElement;
    const from = lastPath.current; lastPath.current = pathname;
    if (firstPath.current) { firstPath.current = false; delete root.dataset.nav; return; }
    root.dataset.nav = "";
    // From the landing page into the application: the sidebar slides in and its sections arrive one after another, so the
    // reader sees where they now are (system.css, "entering the application"). Cleared once it has played.
    if (from === "/" && pathname !== "/") {
      root.dataset.enter = "app";
      window.setTimeout(() => { if (root.dataset.enter === "app") delete root.dataset.enter; }, 900);
    }
  }, [pathname]);

  useEffect(() => {
    const root = document.documentElement;
    let timer = 0;
    // Marks the page as going somewhere. If Next has not got there after 8 s (a script or page-data file that will not
    // load: an old tab after a deploy, a dropped connection), go to the page the plain way: every page is static HTML.
    const pending = (href: string) => {
      const w = window as Window & { __rmNavTarget?: string };
      w.__rmNavTarget = href;
      root.dataset.nav = "pending";
      window.clearTimeout(timer);
      timer = window.setTimeout(() => {
        if (root.dataset.nav === "pending" && w.__rmNavTarget === href) location.assign(href);
        else delete root.dataset.nav;
      }, 8000);
    };
    // A paper, question or result page: a plain visit (lib/wholePages.ts). The bar shows until the browser has the page;
    // there is no second attempt, the browser itself says so if the page can't be reached.
    const visit = (u: URL) => {
      root.dataset.nav = "pending";
      window.clearTimeout(timer);
      timer = window.setTimeout(() => { delete root.dataset.nav; }, 8000);
      location.assign(wholePageUrl(u));
    };
    // Back to a page the browser kept whole: it must not still say "going somewhere".
    const shown = (e: PageTransitionEvent) => { if (e.persisted) { window.clearTimeout(timer); delete root.dataset.nav; } };
    // Fetch a page's data a moment before the click: on hover (mouse) or on the first touch.
    const warmed = new Set<string>();
    const warm = (e: Event) => {
      const a = (e.target as Element | null)?.closest?.("a[href]");
      const raw = a?.getAttribute("href") || "";
      if (!a || !raw.startsWith("/") || raw.startsWith("//") || a.getAttribute("target") || warmed.has(raw)) return;
      const u = new URL(raw, location.href);
      // whole pages have no page data, and a browser asks again for a page it fetched early: two requests for one click
      if (u.pathname === location.pathname || isWholePage(u.pathname)) return;
      warmed.add(raw);
      try { router.prefetch(u.pathname + u.search); } catch { /* prefetch is only a hint */ }
    };
    // The map lists call this to navigate; it only navigates (no transition).
    (window as Window & { __rmGo?: (h: string) => boolean }).__rmGo = (href: string) => {
      const u = new URL(href, location.href);
      if (isWholePage(u.pathname)) { visit(u); return true; }
      pending(u.pathname + u.search + u.hash);
      router.push(u.pathname + u.search + u.hash);
      return true;
    };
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
      if (isWholePage(u.pathname)) { e.preventDefault(); visit(u); return; }                // before Next's <Link> sees it
      pending(u.pathname + u.search + u.hash);
    };
    // A plain <a> (the header badge, links written in server pages) would load the page from scratch: fonts, scripts and
    // all. Next's own <Link> has already handled its click by the time this runs (it calls preventDefault), so what is
    // still unhandled here is a plain anchor to one of our pages: take it through the router instead.
    const onClickAfter = (e: MouseEvent) => {
      if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      const a = (e.target as Element).closest("a[href]");
      if (!a || a.getAttribute("target") || a.hasAttribute("download") || a.closest(".cmdk-scrim, [data-no-vt]")) return;
      const raw = a.getAttribute("href") || "";
      if (!raw.startsWith("/") || raw.startsWith("//")) return;
      const u = new URL(raw, location.href);
      if (!u.pathname.endsWith("/") || u.pathname.startsWith("/_next/") || (u.pathname === location.pathname && u.search === location.search)) return;
      e.preventDefault();
      router.push(u.pathname + u.search + u.hash);
    };
    const pop = () => { (window as Window & { __rmPopAt?: number }).__rmPopAt = Date.now(); };
    window.addEventListener("popstate", pop, true);
    window.addEventListener("pageshow", shown);
    document.addEventListener("click", onClick, true);
    document.addEventListener("click", onClickAfter, false);
    document.addEventListener("pointerover", warm, true);
    document.addEventListener("touchstart", warm, { capture: true, passive: true });
    return () => {
      document.removeEventListener("pointerover", warm, true);
      document.removeEventListener("touchstart", warm, true);
      window.clearTimeout(timer);
      delete (window as Window & { __rmGo?: unknown }).__rmGo;
      document.removeEventListener("click", onClick, true);
      document.removeEventListener("click", onClickAfter, false);
      window.removeEventListener("popstate", pop, true);
      window.removeEventListener("pageshow", shown);
    };
  }, [router]);
  return null;
}

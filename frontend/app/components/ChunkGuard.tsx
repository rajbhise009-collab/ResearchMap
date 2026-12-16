"use client";
// A tab that was opened before a deploy can ask for a script file that no longer exists (a "chunk"). Instead of a dead
// button, reload the page once so it picks up the current build. At most one reload a minute, so it can never loop.
import { useEffect } from "react";

const CHUNK_ERROR = /ChunkLoadError|Loading chunk [\w-]+ failed|Loading CSS chunk|Failed to fetch dynamically imported module|Importing a module script failed|error loading dynamically imported module/i;

export default function ChunkGuard() {
  useEffect(() => {
    const reloadOnce = () => {
      // The visitor clicked a link and its script would not load: take them to that page the plain way.
      const w = window as Window & { __rmNavTarget?: string };
      if (document.documentElement.dataset.nav === "pending" && w.__rmNavTarget) { location.assign(w.__rmNavTarget); return; }
      try {
        const last = Number(sessionStorage.getItem("rm.chunkReload") || 0);
        if (Date.now() - last < 60000) return;
        sessionStorage.setItem("rm.chunkReload", String(Date.now()));
      } catch { /* storage blocked: reload at most once through the flag below */ if ((window as { __rmReloaded?: boolean }).__rmReloaded) return; (window as { __rmReloaded?: boolean }).__rmReloaded = true; }
      location.reload();
    };
    const onError = (e: Event) => {
      const t = e.target as (HTMLScriptElement | HTMLLinkElement | null);
      // a script or stylesheet of ours failed to load
      if (t && (t.tagName === "SCRIPT" || t.tagName === "LINK") && /\/_next\/static\//.test((t as HTMLScriptElement).src || (t as HTMLLinkElement).href || "")) { reloadOnce(); return; }
      const ee = e as ErrorEvent;
      if (CHUNK_ERROR.test(`${ee.message || ""} ${ee.error?.name || ""} ${ee.error?.message || ""}`)) reloadOnce();
    };
    const onRejection = (e: PromiseRejectionEvent) => {
      const r = e.reason as { name?: string; message?: string } | string | undefined;
      const text = typeof r === "string" ? r : `${r?.name || ""} ${r?.message || ""}`;
      if (CHUNK_ERROR.test(text)) reloadOnce();
    };
    window.addEventListener("error", onError, true);
    window.addEventListener("unhandledrejection", onRejection);
    return () => { window.removeEventListener("error", onError, true); window.removeEventListener("unhandledrejection", onRejection); };
  }, []);
  return null;
}

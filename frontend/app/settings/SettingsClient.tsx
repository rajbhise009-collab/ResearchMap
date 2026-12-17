"use client";
// Settings: the theme (light, dark, or follow the system), the library to start in, how motion is handled, and the
// list of everything kept in this browser with a hold-to-confirm "clear everything". Each choice applies at once.
import { useEffect, useState } from "react";
import Link from "next/link";
import { setTheme, THEME_KEY, type ThemeChoice } from "../../lib/theme";
import { storageGet, storageSet, LIBRARY_KEY } from "../../lib/storage";
import { getLibraries } from "../../lib/prefetch";
import { LIBRARY_EVENT } from "../../lib/activeLibrary";
import { keptInThisBrowser, clearEverything, type Kept } from "../../lib/localData";
import { WATCH_EVENT } from "../../lib/watch";
import type { LibrariesManifest } from "../../lib/types";
import { Select } from "../components/Controls";
import HoldButton from "../components/HoldButton";
import Glide from "../components/Glide";
import { toast } from "../../lib/toast";

const THEMES: Array<[ThemeChoice, string]> = [["light", "Light"], ["dark", "Dark"], ["system", "Follow the system"]];

export default function SettingsClient() {
  const [theme, setThemeState] = useState<ThemeChoice>("system");
  const [libs, setLibs] = useState<LibrariesManifest | null>(null);
  const [lib, setLib] = useState("");
  const [kept, setKept] = useState<Kept[] | null>(null);
  const [reduce, setReduce] = useState(false);

  useEffect(() => {
    const sync = () => {
      let t: string | null = null;
      try { t = localStorage.getItem(THEME_KEY); } catch { t = null; }
      setThemeState(t === "light" || t === "dark" ? t : "system");
      setLib(storageGet(LIBRARY_KEY) || "");
      setKept(keptInThisBrowser());
    };
    sync();
    getLibraries().then(setLibs);
    const mq = matchMedia("(prefers-reduced-motion: reduce)");
    setReduce(mq.matches);
    const onMq = () => setReduce(mq.matches);
    mq.addEventListener("change", onMq);
    for (const ev of ["researchmap:theme", WATCH_EVENT, LIBRARY_EVENT]) window.addEventListener(ev, sync);
    return () => {
      mq.removeEventListener("change", onMq);
      for (const ev of ["researchmap:theme", WATCH_EVENT, LIBRARY_EVENT]) window.removeEventListener(ev, sync);
    };
  }, []);

  return (
    <>
      <h2 id="theme-h">Theme</h2>
      <div className="res-pills" role="group" aria-labelledby="theme-h">
        <Glide />
        {THEMES.map(([v, label]) => (
          <button key={v} type="button" className="res-pill" aria-pressed={theme === v}
                  onClick={() => { setTheme(v); setThemeState(v); }}>{label}</button>
        ))}
      </div>

      <h2 id="lib-h">Library to start in</h2>
      <p className="small muted">Search and the library pages open in this library until you pick another.</p>
      <label className="settings-field">Library
        <Select value={lib} aria-describedby="lib-h" onChange={(e) => {
          const v = e.target.value; setLib(v);
          if (v) storageSet(LIBRARY_KEY, v); else { try { localStorage.removeItem(LIBRARY_KEY); } catch { /* unavailable */ } }
          window.dispatchEvent(new CustomEvent(LIBRARY_EVENT, { detail: { slug: v || null } }));
          toast(v ? "Library saved in this browser" : "Back to the default library", "info");
        }}>
          <option value="">The default{libs ? ` (${libs.libraries.find((l) => l.slug === libs.default_slug)?.name ?? ""})` : ""}</option>
          {libs?.libraries.map((l) => <option key={l.slug} value={l.slug}>{l.name}</option>)}
        </Select>
      </label>

      <h2 id="motion-h">Motion</h2>
      <p>Movement on this site is short and only marks a change. It follows your device&rsquo;s
        &ldquo;Reduce motion&rdquo; setting, which is <strong>{reduce ? "on" : "off"}</strong> here
        {reduce ? ": nothing moves." : "."}</p>

      <h2 id="kept-h">What this browser keeps</h2>
      {kept === null ? <p className="muted" aria-busy="true">Reading…</p> : (
        <ul className="kept-list">
          {kept.map((k) => (
            <li key={k.key}><strong>{k.what}</strong>: {k.value ?? <span className="muted">nothing kept</span>}
              {k.key.startsWith("rm.watch") && k.value ? <> · <Link href="/saved/">See them</Link></> : null}</li>
          ))}
        </ul>
      )}
      <p className="small muted">Searches are never kept or sent; see <Link href="/privacy/">Privacy</Link>.</p>
      <HoldButton label="Hold to clear everything" doneLabel="Cleared from this browser"
                  disabled={!!kept && kept.every((k) => k.value === null)}
                  onConfirm={() => { clearEverything(); setKept(keptInThisBrowser()); setLib(""); setThemeState("system"); }} />
    </>
  );
}

"use client";
// The ⌘K entry point. Opens over the whole app, uses the same search
// index and gate the landing page uses, and takes the user directly to
// the first hit (or shows the honest refusal panel inline if the query
// is out-of-domain).
//
// One index, one search function, one gate — the palette can't disagree
// with the landing page because they call the same code.

import { KINDS, KIND_OF_LANG } from "../../lib/kinds";
import { SEARCH_LABEL, SEARCH_PRIVACY } from "../../lib/searchCopy";
import {
  useCallback, useEffect, useMemo, useRef, useState,
} from "react";
import { useRouter } from "next/navigation";
import type {
  GapDoc, PaperDoc, LanguagePack, SearchIndex, SearchResult,
} from "../../lib/types";
import { forgivingSearch } from "../../lib/spell";
import { withSlices } from "../../lib/slices";
import { fieldCards, searchFields, type FieldCards, type FieldLib, type FieldResult } from "../../lib/searchFields";
import { isWholePage, wholePageUrl } from "../../lib/wholePages";
import { asset } from "../../lib/basePath";
import { storageGet, typingInField, LIBRARY_KEY } from "../../lib/storage";
import { cleanQuery, MAX_QUERY } from "../../lib/query";
import { tryHintFor } from "../../lib/examples";
import { handOffQuery } from "../../lib/handoff";
import { getLibraries } from "../../lib/prefetch";
import { setTheme } from "../../lib/theme";
import { toast } from "../../lib/toast";
import { requestMailto } from "./RequestLink";
import "./palette.css";

const DEBOUNCE_MS = 90;

function CommandPalette({ lang, gaps, papers }: {
  lang: LanguagePack;
  gaps: GapDoc[];
  papers: PaperDoc[];
}) {
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState("");
  // Dismissing (Escape, a click outside, the close button) fades and shrinks the palette for 150 ms first: a short
  // exit, so it does not vanish. Choosing a result closes at once (the next page is what matters then).
  const dismiss = useCallback(() => {
    const scrim = document.querySelector<HTMLElement>(".cmdk-scrim");
    if (!scrim || matchMedia("(prefers-reduced-motion: reduce)").matches) { setOpen(false); return; }
    const ease = "cubic-bezier(0.4, 0, 1, 1)";
    scrim.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 150, easing: ease, fill: "forwards" });
    scrim.querySelector(".cmdk")?.animate([{ transform: "none" }, { transform: "scale(0.97)" }], { duration: 150, easing: ease, fill: "forwards" });
    window.setTimeout(() => setOpen(false), 150);
  }, []);
  const [result, setResult] = useState<SearchResult | null>(null);
  const [fixed, setFixed] = useState<string | null>(null);
  const [selected, setSelected] = useState(0);
  const [index, setIndex] = useState<SearchIndex | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const router = useRouter();

  // Resolve the active library's snapshot path (same ?lib= /
  // localStorage / default_slug sequence as everywhere else) and fetch
  // THAT library's search-index. Without this the palette loads the
  // LLM-cal index even when the user has switched to Diet.
  const [activeSnapshot, setActiveSnapshot] = useState<string>("/data");
  const [activeSlug, setActiveSlug] = useState<string | null>(null);
  const [activeName, setActiveName] = useState<string | null>(null);
  // Every library by default; one when the address names it (?lib=) or it is picked in the scope line. `libs`: the
  // libraries being searched together, null while one library is searched.
  const [scope, setScope] = useState<"all" | string | null>(null);
  const [allLibs, setAllLibs] = useState<FieldLib[]>([]);
  const [libs, setLibs] = useState<FieldLib[] | null>(null);
  const [found, setFound] = useState<{ f: FieldResult; cards: FieldCards[] } | null>(null);
  const pickScope = (s: string) => { setIndex(null); setLibs(null); setFound(null); setResult(null); setActiveSlug(null); setActiveName(null); setScope(s); inputRef.current?.focus(); };
  useEffect(() => {
    if (!open || index || libs) return;
    let live = true;
    const loadIndex = async () => {
      let snapshotPath = "/data";
      try {
        const m = await getLibraries();
        if (m) {
          const requested = new URLSearchParams(window.location.search).get("lib");
          const all = (m.libraries || []) as FieldLib[];
          if (live) setAllLibs(all);
          const slug = scope ?? requested;
          if (all.length > 1 && !all.some((l) => l.slug === slug)) { if (live) setLibs(all); return; }
          const lib = (m.libraries || []).find((l: any) => l.slug === slug)
                       || (m.libraries || [])[0];
          if (lib) {
            snapshotPath = lib.snapshot_path;
            if (live) {
              setActiveSnapshot(snapshotPath);
              setActiveSlug(lib.slug);
              setActiveName(lib.name || null);
            }
          }
        }
      } catch {}
      try {
        const rr = await fetch(asset(`${snapshotPath}/search-index.json`));
        if (!rr.ok) return;
        const j: SearchIndex = await rr.json();
        if (live) setIndex(j);
      } catch {}
    };
    loadIndex();
    return () => { live = false; };
  }, [open, index, libs, scope]);

  // Fetch per-library opportunities + papers once the palette opens so
  // the hit→card lookup matches the active library. Falls back to the
  // SSR props if the fetches fail or the library has no file (so
  // legacy single-library deploys keep working).
  const [liveGaps, setLiveGaps] = useState<GapDoc[] | null>(null);
  const [livePapers, setLivePapers] = useState<PaperDoc[] | null>(null);
  useEffect(() => {
    if (!open || !activeSlug) return;
    let live = true;
    (async () => {
      try {
        const [oppR, papR] = await Promise.all([
          fetch(asset(`${activeSnapshot}/opportunities.json`)),
          fetch(asset(`${activeSnapshot}/papers.json`)),
        ]);
        if (oppR.ok && live) {
          const oj = await oppR.json();
          setLiveGaps((oj.items || []).map((o: any) => ({
            slug: o.slug, consumer: o.consumer, dev: {},
          }) as unknown as GapDoc));
        }
        if (papR.ok && live) {
          const pj = await papR.json();
          setLivePapers((pj.items || []).map((p: any) => ({
            wid: p.wid, title: p.title ?? p.wid,
            year: p.year, abstract_only: p.abstract_only,
            domain_centrality: p.domain_centrality, dev: {},
          }) as unknown as PaperDoc));
        }
      } catch {}
    })();
    return () => { live = false; };
  }, [open, activeSlug, activeSnapshot]);

  // ⌘K / Ctrl-K / "/" opens; Esc closes. Shortcuts never fire while the
  // visitor is typing in another field; on a page with the main search box,
  // "/" belongs to that box (Ask.tsx), not to the palette.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const inPalette = document.activeElement instanceof HTMLElement &&
        document.activeElement.classList.contains("cmdk-input");
      const inField = typingInField() && !inPalette;
      if ((e.key === "k" || e.key === "K") && (e.metaKey || e.ctrlKey)) {
        if (inField) return;
        e.preventDefault();
        setOpen((v) => !v);
      } else if (e.key === "/" && !inField && !open && !document.getElementById("ask-input")) {
        e.preventDefault();
        setOpen(true);
      } else if (e.key === "Escape" && open) {
        dismiss();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  // When the palette closes, focus goes back to where it was (never lost
  // to <body>, never trapped).
  const returnFocus = useRef<HTMLElement | null>(null);
  useEffect(() => {
    if (open) {
      returnFocus.current = document.activeElement instanceof HTMLElement
        ? document.activeElement : null;
    } else if (returnFocus.current && document.contains(returnFocus.current)) {
      returnFocus.current.focus();
      returnFocus.current = null;
    }
  }, [open]);

  // The button in the masthead flips the open state — no separate handler.
  // A `#palette` URL fragment also opens it, which doubles as a bookmarkable
  // "quick search" entry from a browser's address bar.
  useEffect(() => {
    const openHandler = () => setOpen(true);
    window.addEventListener("researchmap:open-palette", openHandler);
    const w = window as Window & { __rmOpenPalette?: boolean; __rmPaletteBuf?: string; __rmPaletteReady?: boolean };
    if (window.location.hash === "#palette" || w.__rmOpenPalette) setOpen(true);
    if (w.__rmPaletteBuf) setQ(w.__rmPaletteBuf);       // what was typed while this code was loading
    w.__rmPaletteBuf = "";   // (keys keep being buffered until the input has focus: see the focus effect below)
    w.__rmOpenPalette = false;
    return () => window.removeEventListener("researchmap:open-palette", openHandler);
  }, []);

  // Focus the input the moment the palette opens; when it closes, focus goes back to whatever opened it.
  const opener = useRef<Element | null>(null);
  useEffect(() => {
    if (open) {
      opener.current = document.activeElement;
      requestAnimationFrame(() => {
        inputRef.current?.focus();
        // Anything typed between the palette mounting and the input getting focus was buffered by PaletteLoader: take it
        // now, then the input owns the keys.
        const w = window as Window & { __rmPaletteBuf?: string; __rmPaletteReady?: boolean };
        if (w.__rmPaletteBuf) { const extra = w.__rmPaletteBuf; w.__rmPaletteBuf = ""; setQ((p) => p + extra); }
        w.__rmPaletteReady = true;
      });
    } else {
      setQ(""); setResult(null); setFound(null); setSelected(0);
      const el = opener.current as HTMLElement | null;
      if (el && el !== document.body && document.contains(el)) requestAnimationFrame(() => el.focus());
      opener.current = null;
    }
  }, [open]);

  // Debounced search-as-you-type. The retrieval uses prefix matching
  // on the last typed token (3-char minimum) so partial typing like
  // "alc" surfaces the alcohol gaps mid-type. The verdict is still
  // computed from COMPLETE tokens only inside search(), so a prefix
  // cannot make an OOD query look in_domain.
  useEffect(() => {
    if (!index && !libs) return;
    const trimmed = q.trim();
    if (!trimmed || trimmed.length < 3) {
      setResult(null); setFound(null); setSelected(0); return;
    }
    if (libs) {
      let live = true;
      const t = setTimeout(() => {
        searchFields(libs, q, { prefixLast: true }, () => live).then(async (f) => {
          if (!f) return;
          const cards = await Promise.all(f.groups.slice(0, 3).map((g) => fieldCards(g.lib)));
          if (!live) return;
          setFound({ f, cards }); setSelected(0);
          const c = f.groups[0]?.corrected; setFixed(c ? c.words.map(([, b]) => b).join(", ") : null);
        }).catch(() => { if (live) setFound(null); });
      }, DEBOUNCE_MS);
      return () => { live = false; clearTimeout(t); };
    }
    if (!index) return;
    let cancelSlices = () => {};
    const t = setTimeout(() => {
      cancelSlices = withSlices(index, () => forgivingSearch(index, q, 12, { prefixLast: true }), (f) => {   // close misspellings are forgiven, and said so
        setResult(f.result); setFixed(f.corrected ? f.corrected.words.map(([, b]) => b).join(", ") : null);
        setSelected(0);
      });
    }, DEBOUNCE_MS);
    return () => { clearTimeout(t); cancelSlices(); };
  }, [q, index, libs]);

  const effectiveGaps = liveGaps ?? gaps;
  const effectivePapers = livePapers ?? papers;
  const gapBySlug = useMemo(
    () => new Map(effectiveGaps.map((g) => [g.slug, g])),
    [effectiveGaps]);
  const paperByWid = useMemo(
    () => new Map(effectivePapers.map((p) => [p.wid, p])),
    [effectivePapers]);
  const suffix = activeSlug ? `?lib=${encodeURIComponent(activeSlug)}` : "";

  type Item = { href: string; title: string; full?: string; kind: string; strength?: string };
  const hitItems: Item[] = useMemo(() => {
    if (libs) {
      // a few from each of the best three libraries, each named by its library
      const out: Item[] = [];
      (found?.cards ?? []).forEach((c, i) => {
        const g = found!.f.groups[i], at = `/?lib=${encodeURIComponent(g.lib.slug)}`;
        const hits = (type: string) => g.result.hits.filter((h) => h.type === type).map((h) => h.ref);
        for (const x of hits("opportunity").map((s) => c.gaps.get(s)).filter((x): x is GapDoc => !!x).slice(0, 3)) {
          out.push({ href: `/gap/${x.slug}${at}`, title: x.consumer.headline, full: x.consumer.headline_full, strength: g.lib.name,
                     kind: x.consumer.kind_id && KIND_OF_LANG[x.consumer.kind_id] ? KINDS[KIND_OF_LANG[x.consumer.kind_id]].one : x.consumer.kind });
        }
        for (const p of hits("paper").map((w) => c.papers.get(w)).filter((x): x is PaperDoc => !!x).slice(0, 2)) {
          out.push({ href: `/paper/${p.wid}${at}`, title: p.title ?? p.wid, kind: "Paper", strength: g.lib.name });
        }
      });
      const seen = new Set<string>();                    // a paper in two libraries is listed once
      const once = out.filter((x) => { const k = x.href.split("?")[0]; return !seen.has(k) && !!seen.add(k); });
      return [...once.filter((x) => x.kind !== "Paper"), ...once.filter((x) => x.kind === "Paper")];
    }
    if (!result || result.verdict === "empty") return [];
    // "typing" verdict always shows hits — the trailing word is still
    // being spelled out. OOD with hits also shows them (short OOD-
    // looking queries like "alc" retrieve the alcohol gaps via prefix
    // even though the single word isn't in the vocab).
    if (result.verdict === "typing") { /* fall through to render hits */ }
    const hitsBlocked = result.verdict === "out_of_domain" && result.hits.length === 0;
    if (hitsBlocked) return [];
    const out: Item[] = [];
    for (const h of result.hits) {
      if (h.type === "opportunity") {
        const g = gapBySlug.get(h.ref);
        // Fall back to the hit's own fields when the lookup map doesn't
        // know this slug — see Ask.tsx for the same pattern.
        out.push({
          href: `/gap/${h.ref}/${suffix}`,
          title: g?.consumer.headline_is_quoted
            ? g.consumer.headline
            : (g?.consumer.headline ?? h.title),
          full: g?.consumer.headline_full,
          kind: g?.consumer.kind_id && KIND_OF_LANG[g.consumer.kind_id] ? KINDS[KIND_OF_LANG[g.consumer.kind_id]].one : (g?.consumer.kind ?? (h.kind || "A result")),
          strength: g?.consumer.strength ?? (h.strength || "Unverified lead"),
        });
      } else {
        const p = paperByWid.get(h.ref);
        out.push({
          href: `/paper/${h.ref}/${suffix}`,
          title: p?.title ?? h.title,
          kind: "Paper",
        });
      }
    }
    // Shown in two groups, gaps then papers, as on the search page; each
    // group keeps the search's own order.
    const top = out.slice(0, 10);
    return [...top.filter((x) => x.kind !== "Paper"), ...top.filter((x) => x.kind === "Paper")];
  }, [libs, found, result, gapBySlug, paperByWid, suffix]);

  // Actions: the theme switch, the libraries and the request link. Shown on an empty query and when what is typed matches.
  const actionItems: Item[] = useMemo(() => {
    const all: Item[] = [
      { href: "#action:light", title: "Light theme (survey paper)", kind: "Action" },
      { href: "#action:dark", title: "Dark theme (map room)", kind: "Action" },
      { href: "#action:system", title: "Match my system setting", kind: "Action" },
      { href: "/library/", title: "Browse the libraries", kind: "Action" },
      { href: requestMailto("quick search", q.trim() || undefined), title: "Ask for a field", kind: "Action" },
    ];
    const t = q.trim().toLowerCase();
    if (!t) return all;
    return all.filter((a) => a.title.toLowerCase().includes(t) || (t.length >= 3 && /theme|dark|light|system|library|libraries|field|request/.test(a.title.toLowerCase() + " " + t) && a.title.toLowerCase().split(/\W+/).some((w) => w.length >= 3 && (w.startsWith(t) || t.startsWith(w)))));
  }, [q]);
  // Record ids, fetched only when what is typed looks like one, so "Open record" is offered only for a record that exists.
  const [qids, setQids] = useState<Set<string> | null>(null);
  useEffect(() => {
    if (qids || !/^q[a-z0-9]{7}$/i.test(q.trim())) return;
    fetch(asset("/data/questions/index.json")).then((r) => (r.ok ? r.json() : null))
      .then((d) => { if (d?.items) setQids(new Set((d.items as Array<{ qid: string }>).map((x) => x.qid))); }).catch(() => {});
  }, [q, qids]);
  // Go to: every section, every library, and a question record by its id (Q followed by 7 letters or digits).
  // All of it is a list in this page; nothing is sent anywhere.
  const goItems: Item[] = useMemo(() => {
    const pages: Item[] = [
      ["/overview/", "Overview"], ["/library/", "Libraries"], ["/explore/", "Explore evidence"], ["/matrix/", "Evidence matrix"],
      ["/questions/", "Questions"], ["/papers/", "Papers"], ["/saved/", "Saved"], ["/method/", "Methodology"],
      ["/accuracy/", "Accuracy"], ["/documentation/", "Documentation"], ["/briefs/", "Proposal check"], ["/about/", "About"],
    ].map(([href, title]) => ({ href, title, kind: "Go to" }));
    const libs: Item[] = lang.libraries_note.items.map((l) => ({ href: `/library/${l.slug}/`, title: `${l.name} library`, kind: "Go to" }));
    const t = q.trim().toLowerCase();
    const id = q.trim().toUpperCase();
    const rec = qids?.has(id) ? [{ href: `/q/${id}/`, title: `Open record ${id}`, kind: "Go to" }] : [];
    if (!t) return [];
    return [...rec, ...[...pages, ...libs].filter((x) => x.title.toLowerCase().split(/\W+/).some((w) => w.startsWith(t)) || x.title.toLowerCase().includes(t))].slice(0, 6);
  }, [q, lang, qids]);
  // search hits first (Enter opens the top hit), then the pages, then the actions
  const items: Item[] = useMemo(() => [...hitItems, ...goItems, ...actionItems], [goItems, hitItems, actionItems]);

  // Keep the selected row in view while moving with the arrow keys.
  useEffect(() => {
    document.getElementById(`cmdk-opt-${selected}`)?.scrollIntoView({ block: "nearest" });
  }, [selected]);

  const go = useCallback((href: string) => {
    setOpen(false);
    if (href.startsWith("#action:")) {
      const choice = href.slice(8) as "light" | "dark" | "system";
      setTheme(choice);
      toast(choice === "light" ? "Light theme (survey paper)" : choice === "dark" ? "Dark theme (map room)" : "Matching your system setting", "info");
      return;
    }
    if (href.startsWith("mailto:")) { window.location.href = href; return; }
    const u = new URL(href, window.location.href);
    if (isWholePage(u.pathname)) { window.location.assign(wholePageUrl(u)); return; }
    router.push(href);
  }, [router]);

  const onKeyDown = useCallback((e: React.KeyboardEvent) => {
    if (e.key === "ArrowDown") { e.preventDefault(); setSelected((i) => Math.min(items.length - 1, i + 1)); }
    else if (e.key === "ArrowUp") { e.preventDefault(); setSelected((i) => Math.max(0, i - 1)); }
    else if (e.key === "Enter" && items[selected]) { e.preventDefault(); go(items[selected].href); }
    else if (e.key === "Enter" && q.trim() && !items.length) {
      // A fully-typed query with no hits — send them to the honest landing,
      // in the same library, with the query handed over off-URL (lib/handoff.ts).
      handOffQuery(q, { samePage: true });
      go(`/${suffix}`);
    }
  }, [items, selected, q, go, suffix]);

  if (!open) return null;

  const verdict = libs ? found?.f.verdict : result?.verdict;
  const isTyping = verdict === "typing" || (!libs && !!result?.typing);
  const showOOD = verdict === "out_of_domain";
  const showBorderline = verdict === "borderline" && !isTyping;
  const last = allLibs.find((l) => l.slug === storageGet(LIBRARY_KEY));

  return (
    <div
      className="cmdk-scrim"
      role="dialog" aria-modal="true" aria-label="Quick search"
      onClick={(e) => { if (e.target === e.currentTarget) dismiss(); }}
    >
      <div className="cmdk" onKeyDown={onKeyDown}>
        <div className="cmdk-head ctl-search ctl-search-flat">
          <svg className="cmdk-icon" width="18" height="18" viewBox="0 0 24 24" fill="none"
               stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden>
            <circle cx="11" cy="11" r="7" /><line x1="16.4" y1="16.4" x2="21" y2="21" />
          </svg>
          <input
            ref={inputRef}
            className="cmdk-input ctl-bare"
            placeholder={lang.search.placeholder}
            value={q}
            onChange={(e) => setQ(cleanQuery(e.target.value))}
            maxLength={MAX_QUERY}
            dir="auto"
            aria-label={SEARCH_LABEL}
            role="combobox"
            aria-expanded={items.length > 0}
            aria-controls="cmdk-list"
            aria-autocomplete="list"
            aria-activedescendant={items[selected] ? `cmdk-opt-${selected}` : undefined}
          />
          <button type="button" className="cmdk-close" onClick={() => dismiss()}
                  aria-label="Close quick search">
            Close
          </button>
        </div>
        {libs ? (
          <p className="cmdk-scope">Searching <strong>all {libs.length} libraries</strong>
            {last && <> · <button type="button" className="text-btn" onClick={() => pickScope(last.slug)}>Only {last.name}</button></>}</p>
        ) : activeName && (
          <p className="cmdk-scope">Searching the <strong>{activeName}</strong> library
            {allLibs.length > 1 && <> · <button type="button" className="text-btn" onClick={() => pickScope("all")}>Search all fields</button></>}</p>
        )}
        <div className="cmdk-list" id="cmdk-list" role="listbox" aria-label="Quick search results">
          {!q.trim() && (
            tryHintFor(activeSlug) && <div className="cmdk-empty" role="presentation">{tryHintFor(activeSlug)}</div>
          )}
          {q.trim() && !index && !libs && (
            <div className="cmdk-empty" role="presentation">{lang.search.searching}</div>
          )}
          {fixed && hitItems.length > 0 && (
            <div className="cmdk-empty cmdk-note" role="presentation">Showing results for <strong>{fixed}</strong></div>
          )}
          {[
            { label: "Questions", rows: items.map((it, i) => ({ it, i })).filter((x) => x.it.kind !== "Paper" && x.it.kind !== "Action" && x.it.kind !== "Go to") },
            { label: "Papers", rows: items.map((it, i) => ({ it, i })).filter((x) => x.it.kind === "Paper") },
            { label: "Go to", rows: items.map((it, i) => ({ it, i })).filter((x) => x.it.kind === "Go to") },
            { label: "Actions", rows: items.map((it, i) => ({ it, i })).filter((x) => x.it.kind === "Action") },
          ].filter((g) => g.rows.length > 0).map((g) => (
            <div key={g.label} role="group" aria-labelledby={`cmdk-g-${g.label}`}>
              <div className="cmdk-group" id={`cmdk-g-${g.label}`} role="presentation">{g.label}</div>
              {g.rows.map(({ it, i }) => (
                <a
                  key={it.href}
                  id={`cmdk-opt-${i}`}
                  href={it.href}
                  className="cmdk-item"
                  role="option" aria-selected={i === selected}
                  onMouseEnter={() => setSelected(i)}
                  onClick={(e) => { e.preventDefault(); go(it.href); }}
                >
                  <div className="title" title={it.full}>{it.title}</div>
                  <div className="meta">
                    <span>{it.kind}</span>
                    {it.strength && (<><span aria-hidden>·</span><span>{it.strength}</span></>)}
                  </div>
                </a>
              ))}
            </div>
          ))}
          {showBorderline && (
            <div className="cmdk-empty cmdk-note" role="presentation">
              <strong>{lang.search.borderline.label}</strong>
              {lang.search.borderline.note}
            </div>
          )}
          {/* OOD banner inside the palette only renders when we have NO
              hits — otherwise the retrieval (which may have surfaced
              valid prefix matches like "alc" → the alcohol gaps) is
              what the reader should see. */}
          {showOOD && q.trim() && items.length === 0 && (
            <div className="cmdk-empty cmdk-note" role="presentation">
              <strong>{lang.search.out_of_domain.label}</strong>
              Press Enter to see the full honest-refusal panel.{" "}
              <a href={`/${suffix}`}
                 onClick={(e) => { e.preventDefault(); handOffQuery(q, { samePage: true }); go(`/${suffix}`); }}>
                {libs ? "See what the libraries cover" : "See what this library covers"}
              </a>
            </div>
          )}
        </div>
        <div className="cmdk-foot">
          <span><kbd>↑</kbd><kbd>↓</kbd> move</span>
          <span><kbd>↵</kbd> open</span>
          <span><kbd>esc</kbd> close</span>
          <span className="cmdk-priv">{SEARCH_PRIVACY}</span>
        </div>
      </div>
    </div>
  );
}

export default CommandPalette;

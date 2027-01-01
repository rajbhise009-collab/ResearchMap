"use client";
// The search results: grouped by kind of mark, set-aside items last and greyed, filter pills with counts,
// matched words marked like a highlighter, and a sticky map that rings the region where the matches sit.
import Glide from "./Glide";
import ScopeLine from "./ScopeLine";
import { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import type { GapDoc } from "../../lib/types";
import type { TerrainData } from "../../lib/terrain";
import { asset } from "../../lib/basePath";
import { useRecordMap } from "../../lib/recordMap";
import { useHashParam } from "../../lib/urlstate";
import { toast } from "../../lib/toast";
import { buildSearchLink } from "../../lib/shareLink";
import { saveForBack, peekForBack, justTraversed, clearForBack } from "../../lib/searchState";
import { Glyph, type GlyphShape } from "./Glyph";
import { STATUS, statusForResult, statusWord } from "../../lib/status";
import TitleSource from "./TitleSource";
import { Caveats } from "./plain";
import Terrain from "./Terrain";
import { Select } from "./Controls";
import { LabelBadge } from "./LabelBadge";
import { useLabels, labelOf, labelKey } from "../../lib/labels";

type Group = "disagree" | "open" | "limit" | "method" | "aside";
const GROUPS: Array<{ id: Group; label: string; shape: GlyphShape; word: string }> = [
  { id: "disagree", label: "Disagreements", shape: "diamond", word: "Disagreement" },
  { id: "open", label: "Open questions", shape: "circle", word: "Open" },
  { id: "limit", label: "Recurring limits", shape: "triangle", word: "Recurring limit" },
  { id: "method", label: "Methods that might transfer", shape: "bridge", word: "Method that might transfer" },
  { id: "aside", label: "Checked and set aside", shape: "diamond-open", word: "Set aside" },
];
const groupOf = (g: GapDoc): Group => {
  const c = g.consumer, v = c.verdict;
  if (v === "artifact" || v === "duplicate" || v === "set_aside") return "aside";
  if (c.kind_id === "unfollowed_future_work") return "open";
  if (c.kind_id === "unaddressed_limitation") return "limit";
  if (c.kind_id === "method_transfer") return c.strength === "Unverified lead" ? "aside" : "method";
  return "disagree";
};
/** The glyph and word of one result row. Status decides for a disagreement, never the group it sits in (lib/status.ts). */
function rowStatus(grp: { shape: GlyphShape; word: string }, c: GapDoc["consumer"]): { shape: GlyphShape; word: string } {
  const key = c.kind_id === "disagreement" ? statusForResult(c.kind_id, c.verdict, c.headline) : null;
  return key ? { shape: STATUS[key].shape, word: statusWord(key, c.verdict) } : { shape: grp.shape, word: grp.word };
}
const LITERATURE = new Set<Group>(["open", "limit"]);

/** Wrap the words of the query that appear in `text` in the highlighter marker. */
function Marked({ text, terms }: { text: string; terms: string[] }) {
  if (!terms.length) return <>{text}</>;
  const re = new RegExp(`(${terms.map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})`, "ig");
  return <>{text.split(re).map((p, i) => (i % 2 ? <mark key={i} className="hit">{p}</mark> : p))}</>;
}

export default function SearchResults({ gaps, libSlug, libName, query, readMore }: {
  gaps: GapDoc[]; libSlug: string | null; libName: string; query: string; readMore: string;
}) {
  const recMap = useRecordMap();
  const [fParam, setFParam] = useHashParam("f");
  const lx = useLabels();
  const [labelParam, setLabelParam] = useHashParam("label");   // verification label, kept in the address after the #
  const label = lx.names.some((n) => labelKey(n) === labelParam) ? (labelParam as string) : "all";
  const [sortParam, setSortParam] = useHashParam("sort");    // kept in the address after the #, like the filter; never the search text
  const sort: "best" | "papers" | "title" = sortParam === "papers" || sortParam === "title" ? sortParam : "best";
  const filter: "all" | Group = (["disagree", "open", "limit", "method", "aside"] as string[]).includes(fParam ?? "") ? (fParam as Group) : "all";
  const setFilter = (id: "all" | Group) => setFParam(id === "all" ? null : id, { push: true });
  const [hover, setHover] = useState<string | undefined>();
  const [terrain, setTerrain] = useState<TerrainData | null>(null);
  useEffect(() => {
    setTerrain(null);
    if (!libSlug) return;
    let live = true;
    fetch(asset(`/data/terrain/${libSlug}.json`)).then((r) => (r.ok ? r.json() : null)).then((d) => { if (live) setTerrain(d); }).catch(() => {});
    return () => { live = false; };
  }, [libSlug]);

  // Back to this page: put the scroll where it was once the results are here
  useEffect(() => {
    if (!justTraversed()) return;
    const r = peekForBack();
    if (!r) return;
    let n = 0;
    const go = () => { window.scrollTo(0, r.y); if (++n < 6) setTimeout(go, 150); else clearForBack(); };
    requestAnimationFrame(go);
  }, []);

  const terms = useMemo(() => Array.from(new Set(query.toLowerCase().match(/[a-z0-9][a-z0-9-]{2,}/g) ?? []))
    .filter((t) => !["the", "and", "for", "with", "are", "what", "how", "why", "does", "that", "this", "from"].includes(t)), [query]);
  const rows = gaps.map((g) => ({ g, group: groupOf(g), id: recMap[`/gap/${g.slug}/`] ?? g.slug }));
  const count = (id: Group) => rows.filter((r) => r.group === id).length;
  const pills: Array<{ id: "all" | Group; label: string; n: number }> = [
    { id: "all", label: "All", n: rows.length },
    { id: "disagree", label: "Disagreements", n: count("disagree") },
    { id: "open", label: "Open questions", n: count("open") },
    { id: "aside", label: "Set aside", n: count("aside") },
  ];
  const filtered = rows.filter((r) => (filter === "all" || r.group === filter)
    && (label === "all" || labelKey(labelOf(lx, r.g.slug).name) === label));
  const shown = sort === "best" ? filtered : [...filtered].sort((a, b) => sort === "papers"
    ? (b.g.consumer.paper_count - a.g.consumer.paper_count) || a.g.consumer.headline.localeCompare(b.g.consumer.headline)
    : a.g.consumer.headline.localeCompare(b.g.consumer.headline));
  const hits = rows.map((r) => r.id);
  // Swipe between the filter tabs on a phone: a clearly sideways swipe (60 px, at least twice as wide as tall) moves to
  // the next or previous filter, and the list slides in from that side. Vertical scrolling is never caught.
  const mainRef = useRef<HTMLDivElement>(null);
  const touch = useRef<{ x: number; y: number } | null>(null);
  const swipeStart = (e: React.TouchEvent) => {
    const t = e.target as Element;
    touch.current = t.closest(".res-pills, .res-map, input, select, .table-scroll") ? null : { x: e.touches[0].clientX, y: e.touches[0].clientY };
  };
  const swipeEnd = (e: React.TouchEvent) => {
    const s0 = touch.current; touch.current = null;
    if (!s0) return;
    const dx = e.changedTouches[0].clientX - s0.x, dy = e.changedTouches[0].clientY - s0.y;
    if (Math.abs(dx) < 60 || Math.abs(dx) < 2 * Math.abs(dy)) return;
    const tabs = pills.filter((p) => p.n > 0 || p.id === "all").map((p) => p.id);
    const i = tabs.indexOf(filter), j = i + (dx < 0 ? 1 : -1);
    if (i < 0 || j < 0 || j >= tabs.length) return;
    setFilter(tabs[j]);
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    requestAnimationFrame(() => requestAnimationFrame(() => {        // after the new filter has rendered
      mainRef.current?.querySelectorAll<HTMLElement>(".res-group").forEach((g) =>
        g.animate([{ transform: `translateX(${dx < 0 ? 28 : -28}px)`, opacity: 0.3 }, { transform: "none", opacity: 1 }],
                  { duration: 380, easing: "cubic-bezier(0.22, 1, 0.36, 1)" }));
    }));
  };
  // Opt-in only: the text goes into the copied link after the #, never into the address bar (lib/shareLink.ts).
  const copySearchLink = async () => {
    const url = buildSearchLink(query, libSlug, filter === "all" ? null : filter);
    toast("Link copied. The search text is in the part after the # and is never sent to a server.");
    let ok = false;
    try { await navigator.clipboard.writeText(url); ok = true; } catch { /* blocked */ }
    if (!ok) toast("Your browser blocked copying, so no link was made.", "warn");
  };

  return (
    <div className="res-grid" onClickCapture={(e) => { if ((e.target as Element).closest("a[href]")) saveForBack(query, libSlug); }}>
      <div className="res-main" ref={mainRef} onTouchStart={swipeStart} onTouchEnd={swipeEnd}>
        <h2 className="res-h">What {libName} holds on <span className="lit">‘{query}’</span></h2>
        <ScopeLine query={query} libSlug={libSlug} libName={libName} />
        <div className="res-pills" role="group" aria-label="Filter results">
          <Glide />
          {pills.filter((p) => p.n > 0 || p.id === "all").map((p) => (
            <button key={p.id} type="button" className="res-pill" aria-pressed={filter === p.id} onClick={() => setFilter(p.id)}>
              {p.label} <span className="tnum">{p.n}</span>
            </button>
          ))}
        </div>
        <div className="res-tools">
          <label className="res-sort">Sort within each group
            <Select value={sort} onChange={(e) => setSortParam(e.target.value === "best" ? null : e.target.value)}>
              <option value="best">Best match first</option>
              <option value="papers">Most papers first</option>
              <option value="title">Title, A to Z</option>
            </Select>
          </label>
          <label className="res-sort">Checked how far
            <Select value={label} onChange={(e) => setLabelParam(e.target.value === "all" ? null : e.target.value)}>
              <option value="all">Any label</option>
              {lx.names.map((n) => <option key={n} value={labelKey(n)}>{n}</option>)}
            </Select>
          </label>
          <span className="res-share"><button type="button" className="cite-btn" data-act="shared" onClick={copySearchLink}>Copy link to this search</button></span>
        </div>
        {GROUPS.map((grp) => {
          const items = shown.filter((r) => r.group === grp.id);
          if (!items.length) return null;
          return (
            <section key={grp.id} className={`res-group${grp.id === "aside" ? " is-aside" : ""}`} aria-label={grp.label}>
              <h3 className="res-group-h">{grp.label}</h3>
              {grp.id === "aside" && <p className="small muted">Set aside means a check did not support it. It is shown so nothing is hidden, and it is not counted.</p>}
              <div className="results-list res-list">
                {items.map(({ g, id }) => {
                  const c = g.consumer, href = `/gap/${g.slug}/`;
                  return (
                    <article key={g.slug} data-mark={id} className={`result res${hover === id ? " is-hover" : ""}`} onMouseEnter={() => setHover(id)} onMouseLeave={() => setHover(undefined)}
                        onFocus={() => setHover(id)} onBlur={() => setHover(undefined)}>
                      <div className="res-row">
                        <h4 className={LITERATURE.has(grp.id) && !c.title_by ? "lit res-title" : "res-title"}>
                          <Link prefetch={false} href={href} title={c.headline_full}><Marked text={c.headline} terms={terms} /></Link>
                        </h4>
                        <span className="status res-status"><Glyph shape={rowStatus(grp, c).shape} />
                          {rowStatus(grp, c).word}</span>
                      </div>
                      <TitleSource by={c.title_by} words={c.paper_words} />
                      <p className="small muted">{c.paper_count} {c.paper_count === 1 ? "paper" : "papers"}
                        {c.verdict_label && c.verdict_label !== rowStatus(grp, c).word ? ` · ${c.verdict_label}` : ""}{c.strength ? ` · ${c.strength}` : ""}
                        {recMap[href] && <> · <Link prefetch={false} href={`/q/${recMap[href]}/`}>Question record {recMap[href]}</Link></>}</p>
                      <p className="small"><LabelBadge slug={g.slug} /></p>
                      <Caveats items={c.caveats} />
                      <p className="small res-why">{c.why} <Link prefetch={false} href={href}>{readMore}</Link></p>
                    </article>
                  );
                })}
              </div>
            </section>
          );
        })}
      </div>
      {terrain && (
        <aside className="res-map" aria-label="Where the matches sit on the map"
               onMouseOver={(e) => { const m = (e.target as Element).closest("a.mark"); setHover(m?.getAttribute("data-mark") ?? undefined); }}
               onMouseLeave={() => setHover(undefined)}
               onFocus={(e) => { const m = (e.target as Element).closest("a.mark"); const id = m?.getAttribute("data-mark"); if (id) { setHover(id);
                 const a = document.querySelector(`article[data-mark="${CSS.escape(id)}"]`) as HTMLElement | null;
                 if (a) { const b = a.getBoundingClientRect(); if (b.bottom < 0 || b.top > innerHeight) window.scrollBy({ top: b.top - innerHeight / 3, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }); } } }}>
          <Terrain data={terrain} crop theme="chart" labels thin hits={hits} featured={hover} />
          <p className="small muted">Rings show where the matches sit. {terrain.caption}</p>
          {libSlug && <Link prefetch={false} className="small" href={`/library/${libSlug}/`}>Open the map</Link>}
        </aside>
      )}
    </div>
  );
}

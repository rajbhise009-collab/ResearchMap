// Build-time data readers (server components / generateStaticParams).
// Reads the static snapshot in public/data — no network, no API server.
import fs from "fs";
import path from "path";
import { pairName } from "./pairNames";
import { waitingLine, waitingPairs } from "./pairTitle";
import type {
  Opportunity, PaperSummary, PaperDetail, Stats, Finding, LanguagePack,
  GapDoc, PaperDoc, LibrariesManifest, LibraryManifest, SiteFacts,
} from "./types";

const DATA = path.join(process.cwd(), "public", "data");
function read<T>(rel: string): T {
  return JSON.parse(fs.readFileSync(path.join(DATA, rel), "utf8")) as T;
}

/** The 3-library manifest — read at build time so the switcher, the
 *  hero and the language pack can all agree on what's available. */
export function getLibraries(): LibrariesManifest {
  return read<LibrariesManifest>("libraries.json");
}

/** Union of every paper id / opportunity slug across every library —
 *  used by generateStaticParams so each detail URL exists in the static
 *  export regardless of which library owns it. The client component at
 *  the route then fetches from the active library's snapshot; if the
 *  id doesn't exist there, it renders the NotInLibrary fallback. */
export function allPaperWidsAcrossLibraries(): string[] {
  const wids = new Set<string>();
  const manifest = getLibraries();
  for (const lib of manifest.libraries) {
    // snapshot_path is /data or /data/library/<slug>; on disk it's
    // public/data/... — strip the leading /data/ or use root.
    const relBase = lib.snapshot_path === "/data"
      ? "" : lib.snapshot_path.replace(/^\/data\//, "");
    try {
      const paperDir = path.join(DATA, relBase, "paper");
      for (const f of fs.readdirSync(paperDir)) {
        if (f.endsWith(".json")) wids.add(f.slice(0, -5));
      }
    } catch { /* library may not have paper/ yet */ }
  }
  return Array.from(wids).sort();
}

export function allOpportunitySlugsAcrossLibraries(): string[] {
  const slugs = new Set<string>();
  const manifest = getLibraries();
  for (const lib of manifest.libraries) {
    const relBase = lib.snapshot_path === "/data"
      ? "" : lib.snapshot_path.replace(/^\/data\//, "");
    try {
      const oppDir = path.join(DATA, relBase, "opportunity");
      for (const f of fs.readdirSync(oppDir)) {
        if (f.endsWith(".json")) slugs.add(f.slice(0, -5));
      }
    } catch { /* library may not have opportunity/ yet */ }
  }
  return Array.from(slugs).sort();
}

export function getOpportunities(): Opportunity[] {
  return read<{ items: Opportunity[] }>("opportunities.json").items;
}
export function getOpportunity(slug: string): Opportunity {
  return read<Opportunity>(`opportunity/${slug}.json`);
}
export function getPapers(): PaperSummary[] {
  return read<{ items: PaperSummary[] }>("papers.json").items;
}
export function getPaper(wid: string): PaperDetail {
  return read<PaperDetail>(`paper/${wid}.json`);
}
export function getStats(): Stats {
  return read<Stats>("stats.json");
}
export function getFindings(): Finding[] {
  return read<{ items: Finding[] }>("findings.json").items;
}
export function getFinding(slug: string): Finding {
  const f = getFindings().find((x) => x.slug === slug);
  if (!f) throw new Error(`finding not found: ${slug}`);
  return f;
}

// The single translation layer, authored in Python and read here. The
// frontend must never hard-code consumer copy of its own.
export function getLanguage(): LanguagePack {
  return read<LanguagePack>("language.json");
}

// Trimmed payloads for client components: the plain-English face plus the
// raw values developer mode reveals, without the evidence trails.
export function getGapDocs(): GapDoc[] {
  return getOpportunities().map((o) => ({
    slug: o.slug,
    consumer: o.consumer,
    dev: {
      id: o.id,
      scorer: o.scorer,
      gap_type: o.gap_type,
      rank: o.rank,
      score: o.score,
      confidence: o.confidence,
      confidence_tier: o.confidence_tier,
      trust: o.trust,
      confirm_status: o.confirm_status ?? "null",
      caveat_codes: o.caveats.map((c) => c.code),
      supporting_paper_ids: o.supporting_papers.map((p) => p.paper_id),
      relationship_ids: o.relationship_ids,
      component_scores: o.component_scores,
    },
  }));
}

export function getPaperDocs(): PaperDoc[] {
  return getPapers().map((p) => ({
    wid: p.wid,
    title: p.title ?? p.wid,
    year: p.year,
    abstract_only: p.abstract_only,
    domain_centrality: p.domain_centrality,
    input_source: p.input_source,
    doi: p.doi ?? null, venue: p.venue ?? null,
    authors: p.authors ?? null, n_authors: p.n_authors ?? null, is_oa: p.is_oa ?? null, excerpt: p.excerpt ?? null,
    dev: {
      paper_id: p.paper_id,
      input_source: p.input_source,
      abstract_only: p.abstract_only,
      domain_centrality: p.domain_centrality,
      provenance: p.provenance ?? "null",
      doi: p.doi ?? "null",
      year: p.year ?? "null",
    },
  }));
}

// ---- Library ownership (build time) --------------------------------------

function relBase(snapshotPath: string): string {
  return snapshotPath === "/data" ? "" : snapshotPath.replace(/^\/data\//, "");
}

/** Libraries (manifest order) whose snapshot contains this id. A deep link
 *  uses this to open in the owning library (lib/activeLibrary.ts). */
export function ownersOf(kind: "paper" | "opportunity", id: string): string[] {
  const out: string[] = [];
  for (const lib of getLibraries().libraries) {
    if (fs.existsSync(path.join(DATA, relBase(lib.snapshot_path), kind, `${id}.json`))) {
      out.push(lib.slug);
    }
  }
  return out;
}

/** The owning library (default among owners, else first) — what a link
 *  without ?lib opens, and therefore what the page's metadata describes. */
export function primaryOwner(kind: "paper" | "opportunity", id: string): LibraryManifest | null {
  const m = getLibraries();
  const owners = ownersOf(kind, id);
  const slug = owners.includes(m.default_slug) ? m.default_slug : owners[0];
  return m.libraries.find((l) => l.slug === slug) ?? null;
}

export function readFromLibrary<T>(lib: LibraryManifest, rel: string): T {
  return read<T>(path.join(relBase(lib.snapshot_path), rel));
}

/** The pre-registered validation result (backend/app/validation/report_v1.py). */
export interface ValidationSummary {
  verdict: string; plain: string; protocol_commit: string; n: number; addressed: number;
  n_required: number; power: number; engine_auc: number; engine_auc_ci: [number, number];
  citation_auc: number; citation_auc_ci: [number, number]; recency_auc: number; random_auc: number;
}
export function getValidation(): ValidationSummary | null {
  try { return read<ValidationSummary>("validation.json"); } catch { return null; }
}

/** The whole site in numbers. A paper that sits in two libraries counts once, so this is a little less than the
 *  libraries' own counts added up. */
let _totals: { papers: number; fullText: number; shared: number; libraries: number } | null = null;
export function siteTotals() {
  if (_totals) return _totals;
  const libs = getLibraries().libraries, full = new Map<string, boolean>();
  let rows = 0;
  for (const l of libs) for (const p of readFromLibrary<{ items: PaperSummary[] }>(l, "papers.json").items) {
    rows += 1; full.set(p.wid, full.get(p.wid) || !p.abstract_only);
  }
  return _totals = { papers: full.size, fullText: [...full.values()].filter(Boolean).length, shared: rows - full.size, libraries: libs.length };
}

/** Facts for the trust pages and library headers (backend/app/api/site_facts.py). */
export function getSiteFacts(): SiteFacts {
  const s = read<SiteFacts>("site-facts.json");
  // "none were found" is only true when no flagged pair is waiting for a check
  return { ...s, libraries: s.libraries.map((l) => (!waitingPairs(l) ? l : { ...l, results: l.results.map((r) =>
    (r.type === "unresolved_contradictions" && r.count === 0 ? { ...r, note: waitingLine(waitingPairs(l)) } : r)) })) };
}

/** The headline of every result page the build makes, listed or not (a
 *  retired or not-yet-checked result keeps its page, so its title must not
 *  collide either: weekly run 2026-12-09-2 built two unlisted ML fairness
 *  results whose clipped titles matched). */
let _builtHeadlines: string[] | null = null;
function builtGapHeadlines(): string[] {
  if (_builtHeadlines) return _builtHeadlines;
  const out: string[] = [];
  for (const lib of getLibraries().libraries) {
    const relBase = lib.snapshot_path === "/data" ? "" : lib.snapshot_path.replace(/^\/data\//, "");
    const oppDir = path.join(DATA, relBase, "opportunity");
    let files: string[] = [];
    try { files = fs.readdirSync(oppDir).filter((f) => f.endsWith(".json")).sort(); } catch { continue; }
    for (const f of files) {
      const h = JSON.parse(fs.readFileSync(path.join(oppDir, f), "utf8"))?.consumer?.headline;
      if (typeof h === "string") out.push(pairName(f.slice(0, -5), h));
    }
  }
  _builtHeadlines = out;
  return out;
}

/** Gap headlines that appear on more than one card (across all libraries).
 *  Their page titles get a distinguishing suffix so every title is unique. */
let _dupHeadlines: Set<string> | null = null;
export function duplicateGapHeadlines(): Set<string> {
  if (_dupHeadlines) return _dupHeadlines;
  const count = new Map<string, number>();
  for (const h of builtGapHeadlines()) count.set(h, (count.get(h) || 0) + 1);
  _dupHeadlines = new Set([...count.entries()].filter(([, n]) => n > 1).map(([h]) => h));
  return _dupHeadlines;
}

/** Gap headlines whose page title collides with another's once
 *  clipped (two long headlines that differ only near the end). Their titles
 *  get the same distinguishing suffix as identical headlines. */
/** As long as a title of 70 characters leaves room for once the tag is added (see app/gap/[slug]/page.tsx). */
export const GAP_HEAD = 61;
let _clipDup: Set<string> | null = null;
export function clippedTitleCollisions(clipFn: (s: string, n: number) => string): Set<string> {
  if (_clipDup) return _clipDup;
  const byClip = new Map<string, Set<string>>();
  for (const h of builtGapHeadlines()) {
    const c = clipFn(h, GAP_HEAD);
    if (!byClip.has(c)) byClip.set(c, new Set());
    byClip.get(c)!.add(h);
  }
  _clipDup = new Set([...byClip.values()].filter((hs) => hs.size > 1).flatMap((hs) => [...hs]));
  return _clipDup;
}

/** Every paper page's title. Papers whose clipped titles would read the same get their year, and then their id, at the end. */
let _paperTitles: Map<string, string> | null = null;
export function paperPageTitles(clipFn: (s: string, n: number) => string, max: number): Map<string, string> {
  if (_paperTitles) return _paperTitles;
  const rows = allPaperWidsAcrossLibraries().map((wid) => {
    const p = readFromLibrary<{ title?: string | null; year?: number | string | null }>(primaryOwner("paper", wid)!, `paper/${wid}.json`);
    return { wid, title: p.title || wid, year: p.year };
  });
  const tagged = (r: (typeof rows)[number], tag: string) => `${clipFn(r.title, max - tag.length - 3)} (${tag})`;
  const repeats = (of: (r: (typeof rows)[number]) => string) => {
    const n = new Map<string, number>();
    for (const r of rows) n.set(of(r), (n.get(of(r)) ?? 0) + 1);
    return (r: (typeof rows)[number]) => n.get(of(r))! > 1;
  };
  const same = repeats((r) => clipFn(r.title, max).toLowerCase());
  const dated = (r: (typeof rows)[number]) => (r.year ? tagged(r, String(r.year)) : clipFn(r.title, max));
  const sameYear = repeats((r) => dated(r).toLowerCase());
  return _paperTitles = new Map(rows.map((r) => [r.wid, !same(r) ? r.title : sameYear(r) ? tagged(r, r.wid) : dated(r)]));
}

let _namesakes: Set<string> | undefined;
/** Papers that share a first author, a year and the opening words of their first finding with another paper: their search
 *  snippet gives the title instead, so that the two differ. */
export function namesakePapers(): Set<string> {
  if (_namesakes) return _namesakes;
  const by = new Map<string, string[]>();
  for (const wid of allPaperWidsAcrossLibraries()) {
    const p = readFromLibrary<{ authors?: string[] | null; year?: number | string | null; claims?: Array<{ text: string }> }>(primaryOwner("paper", wid)!, `paper/${wid}.json`);
    const k = `${p.authors?.[0]}|${p.year}|${p.claims?.[0]?.text.slice(0, 20) ?? wid}`;
    by.set(k, [...(by.get(k) ?? []), wid]);
  }
  return _namesakes = new Set([...by.values()].filter((w) => w.length > 1).flat());
}

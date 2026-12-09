// Build-time data for one library page, so /library/ and /library/<slug>/
// carry their full content in the static HTML (readable without JavaScript).
import fs from "fs";
import path from "path";
import { getLibraries, readFromLibrary } from "./data";
import type { LibraryManifest, Stats } from "./types";

export interface LibraryBundle {
  library: LibraryManifest;
  stats: Stats;
  opps: { total: number; items: Array<{ slug: string; consumer: { kind_id: string } }> };
  findings: { items: Array<{ slug: string; title: string }> };
  changes: { since: string; items: Array<{ kind: "result" | "paper"; slug?: string; wid?: string;
             headline: string; date: string; status: string; reason: string }> } | null;
  datasets: { distinct_datasets: number; shared_datasets: number;
              datasets: Array<{ name: string; papers: string[] }> } | null;
}

function maybe<T>(lib: LibraryManifest, rel: string): T | null {
  const base = lib.snapshot_path === "/data" ? "" : lib.snapshot_path.replace(/^\/data\//, "");
  const f = path.join(process.cwd(), "public", "data", base, rel);
  return fs.existsSync(f) ? (JSON.parse(fs.readFileSync(f, "utf8")) as T) : null;
}

function pickStats(st: Stats): Stats {
  const { papers, full_text, abstract_only, audit_doubts, core, peripheral, relationships } = st as Stats & Record<string, unknown>;
  return { papers, full_text, abstract_only, audit_doubts, core, peripheral, relationships } as unknown as Stats;
}

export function libraryBundle(lib: LibraryManifest): LibraryBundle {
  const opps = readFromLibrary<LibraryBundle["opps"]>(lib, "opportunities.json");
  const ds = maybe<NonNullable<LibraryBundle["datasets"]>>(lib, "datasets.json");
  return {
    library: lib,
    // only the fields the page shows (the developer-mode extras stay in stats.json)
    stats: pickStats(readFromLibrary<Stats>(lib, "stats.json")),
    // only what the page shows: each result's kind (counts by kind)
    opps: { total: opps.total, items: opps.items.map((o) => ({ slug: o.slug, consumer: { kind_id: o.consumer.kind_id } })) },
    findings: { items: (maybe<LibraryBundle["findings"]>(lib, "findings.json")?.items || [])
                        .map((f) => ({ slug: f.slug, title: f.title })) },
    changes: maybe<LibraryBundle["changes"]>(lib, "changes.json"),
    datasets: ds ? { distinct_datasets: ds.distinct_datasets, shared_datasets: ds.shared_datasets,
                     datasets: ds.datasets.filter((d) => d.papers.length > 1) } : null,
  };
}

export function librarySlugs(): string[] {
  return getLibraries().libraries.map((l) => l.slug);
}
export function libraryBySlug(slug: string): LibraryManifest | null {
  return getLibraries().libraries.find((l) => l.slug === slug) ?? null;
}
export function defaultLibrary(): LibraryManifest {
  const m = getLibraries();
  return m.libraries.find((l) => l.slug === m.default_slug) ?? m.libraries[0];
}

// Sample briefs (backend/app/api/briefs.py -> public/data/briefs/). Build time only.
import fs from "fs";
import path from "path";

const DIR = path.join(process.cwd(), "public", "data", "briefs");

export interface BriefSummary {
  slug: string; question: string; library: string; library_name: string; n_results: number; n_papers: number;
}
export interface Brief {
  slug: string; question: string; library: string; library_name: string; library_papers: number;
  not_advice_note: string | null; method: string; accuracy: string; other_matching_papers: number;
  results: Array<{ slug: string; kind_id: string; kind: string; headline: string; headline_full?: string; title_by?: "ai"; paper_words?: string; strength?: string; papers: string[] }>;
  papers: Array<{ wid: string; title: string | null; year: number | null; read_from: string }>;
}

export function getBriefs(): BriefSummary[] {
  const f = path.join(DIR, "index.json");
  return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, "utf8")).items : [];
}
export function getBrief(slug: string): Brief {
  return JSON.parse(fs.readFileSync(path.join(DIR, `${slug}.json`), "utf8"));
}

/** The brief's library matrix (public/data/.../matrix.json), read at build time. */
export function getLibraryMatrix(library: string): unknown {
  const libs = JSON.parse(fs.readFileSync(path.join(process.cwd(), "public", "data", "libraries.json"), "utf8")).libraries;
  const lib = libs.find((l: { slug: string }) => l.slug === library);
  const rel = lib.snapshot_path === "/data" ? "" : lib.snapshot_path.replace(/^\/data\//, "");
  return JSON.parse(fs.readFileSync(path.join(process.cwd(), "public", "data", rel, "matrix.json"), "utf8"));
}

// Question records (backend/app/api/questions.py -> public/data/questions/),
// the /accuracy figures (backend/app/api/accuracy.py) and the one status
// vocabulary every page uses. Build time only.
import fs from "fs";
import path from "path";
import type { GlyphShape } from "../app/components/Glyph";

const DATA = path.join(process.cwd(), "public", "data");
function readJson<T>(rel: string, fallback: T): T {
  const f = path.join(DATA, rel);
  return fs.existsSync(f) ? (JSON.parse(fs.readFileSync(f, "utf8")) as T) : fallback;
}

export interface HistoryEvent {
  date: string | null; event: string; detail: string; paper_ids: string[]; source?: string;
}
export interface RecordSummary {
  qid: string; kind: "open question" | "disagreement" | "limitation"; library: string; title: string; title_full?: string;
  status: "listed" | "no longer listed"; verdict: string | null; first_seen: string | null;
  result_path: string | null; events: number;
}
export interface QuestionRecord extends Omit<RecordSummary, "events"> {
  result_slug: string; paper_ids: string[]; history: HistoryEvent[];
  related_proposals: Array<{ qid: string; why: string }>; related_note: string;
}

export function getRecords(): RecordSummary[] {
  return readJson<{ items: RecordSummary[] }>("questions/index.json", { items: [] }).items;
}
export function getRecord(qid: string): QuestionRecord {
  return readJson<QuestionRecord>(`questions/${qid}.json`, null as unknown as QuestionRecord);
}
export function recordForResult(slug: string): string | null {
  const m = readJson<Record<string, string>>("questions/by-result.json", {});
  return m[`/gap/${slug}/`] ?? null;
}

// ---- one status vocabulary ------------------------------------------------
// A word first, a shape second, never colour alone (the colour only tints
// the shape). Used by every template.

export type StatusKey = "open" | "partly" | "addressed" | "real" | "set-aside" | "unchecked" | "limit" | "gone";
export const STATUS: Record<StatusKey, { word: string; shape: GlyphShape; explain: string }> = {
  open: { word: "Open", shape: "circle", explain: "No paper in this library has taken it up yet." },
  partly: { word: "Partly addressed", shape: "half", explain: "A later paper took up part of it." },
  addressed: { word: "Addressed", shape: "dot", explain: "A later paper in this library was judged to address it." },
  real: { word: "Disagreement: real", shape: "diamond", explain: "Checked by hand against the papers: the claims conflict." },
  "set-aside": { word: "Disagreement: set aside", shape: "diamond-open",
                 explain: "Checked by hand: the papers measure different things, or one restates the other." },
  unchecked: { word: "Not yet checked", shape: "circle-dash", explain: "Flagged by code; nobody has checked it by hand yet." },
  limit: { word: "Recurring limit", shape: "triangle", explain: "Several independent teams report the same wall." },
  gone: { word: "No longer listed", shape: "dash", explain: "It left the library's results; its history stays here." },
};

export function statusOf(r: Pick<RecordSummary, "kind" | "status" | "verdict">, history?: HistoryEvent[]): StatusKey {
  if (r.status === "no longer listed") {
    const last = [...(history || [])].reverse().find((e) => e.event === "status changed");
    const d = (last?.detail || "").toLowerCase();
    if (d.startsWith("now addressed")) return "addressed";
    if (d.startsWith("partly addressed")) return "partly";
    return "gone";
  }
  if (r.kind === "disagreement") {
    if (r.verdict === "genuine") return "real";
    if (r.verdict === "artifact" || r.verdict === "duplicate") return "set-aside";
    return "unchecked";
  }
  if (r.kind === "limitation") return "limit";
  return "open";
}

// ---- /accuracy --------------------------------------------------------------

export interface Accuracy {
  status_line: string;
  validation_v1: {
    verdict: string; plain: string; n: number; addressed: number; n_required: number; power: number;
    rows: Array<{ ranking: string; auc: number; ci: [number, number] | null }>;
    protocol_commit: string; links: { result: string; protocol: string };
  };
  benchmark: { status: string; document: string; registration_commit: string; raters: string;
               rules: Array<{ rule: string; measure: string; passes_if: string }> };
  lead_churn: null | { before: Record<string, string>; after: Record<string, string>; runs?: unknown[] };
  disagreement_audit: { audited: number; by_verdict: Record<string, number>; genuine_share: number | null;
                        basis?: string; not_expert_review?: boolean };
  method_transfer_confirmations: { checked: number; by_verdict: Record<string, number>; worth_a_look_share: number | null };
  measurements: Array<{ id: string; what: string; method: string; measured_on: string; source: string;
                        rows: Array<{ matcher: string; precision: number; recall: number; f1: number }>;
                        used_on_site: string }>;
  coverage: { libraries: Array<{ library: string; name: string; papers: number; full_text: number; abstract_only: number }>;
              total: { papers: number; full_text: number; abstract_only: number } };
  paper_flags: { retracted_openalex: number; retraction_checked_on: string; crossref_events: number;
                 crossref_by_type: Record<string, number> };
  brief_costs?: Array<{ brief: string; made_on: string; papers_read: number; projected_inr: number | null;
                         padded_inr: number | null; actual_inr: number; per_paper_inr: number; mode: string }>;
  not_yet_measured: string[];
  known_limitations: string[];
}
export function getAccuracy(): Accuracy {
  return readJson<Accuracy>("accuracy.json", null as unknown as Accuracy);
}

export function longDate(iso: string | null | undefined): string {
  if (!iso) return "unknown date";
  const [y, m, d] = iso.split("-").map(Number);
  const months = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
                  "October", "November", "December"];
  return d ? `${d} ${months[m - 1]} ${y}` : `${months[m - 1]} ${y}`;
}

export { plain } from "./plainIds";

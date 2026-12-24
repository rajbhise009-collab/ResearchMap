// Question records (backend/app/api/questions.py -> public/data/questions/),
// the /accuracy figures (backend/app/api/accuracy.py) and the one status
// vocabulary every page uses. Build time only.
import fs from "fs";
import path from "path";
import { pairName, slugOf } from "./pairNames";
import { isLessSure } from "./pairTitle";

const DATA = path.join(process.cwd(), "public", "data");
function readJson<T>(rel: string, fallback: T): T {
  const f = path.join(DATA, rel);
  return fs.existsSync(f) ? (JSON.parse(fs.readFileSync(f, "utf8")) as T) : fallback;
}

export interface HistoryEvent {
  date: string | null; event: string; detail: string; paper_ids: string[]; source?: string;
}
export type CheckedAgainst = "full text" | "abstracts" | "full text of one paper";
export interface RecordSummary {
  qid: string; kind: "open question" | "disagreement" | "limitation"; library: string; title: string; title_full?: string;
  /** "ai": a plain title written by AI from the paper's sentence or the two claims (data/titles/) */
  title_by?: "ai"; checked_against?: CheckedAgainst;
  status: "listed" | "no longer listed"; verdict: string | null; first_seen: string | null;
  result_path: string | null; events: number;
}
export interface QuestionRecord extends Omit<RecordSummary, "events"> {
  /** the next step, as extracted from the paper, that an open question's title was written from */
  paper_words?: string;
  result_slug: string; paper_ids: string[]; history: HistoryEvent[];
  label?: { name: string; why: string; since?: string; pending_since?: string };
  related_proposals: Array<{ qid: string; why: string }>; related_note: string;
}

export interface LabelsSummary {
  names: string[]; definitions: Record<string, string>; pending_note: string; pending: number; validated: number;
  counts: Record<string, Record<string, number>>;
}
export function getLabelsSummary(): LabelsSummary {
  return readJson<LabelsSummary>("labels-summary.json", { names: [], definitions: {}, pending_note: "", pending: 0,
                                                          validated: 0, counts: {} });
}

/** A pair named by its two papers no longer needs the data's own full line (tooltips and map labels would show that instead). */
function named<T extends { title: string; title_full?: string }>(r: T, slug: string): T {
  const title = pairName(slug, r.title);
  return title === r.title ? r : { ...r, title, title_full: undefined };
}
let records: RecordSummary[] | null = null;
export function getRecords(): RecordSummary[] {
  return records ??= readJson<{ items: RecordSummary[] }>("questions/index.json", { items: [] }).items
    .map((r) => named(r, slugOf(r.result_path)));
}
export function getRecord(qid: string): QuestionRecord {
  const r = readJson<QuestionRecord>(`questions/${qid}.json`, null as unknown as QuestionRecord);
  return r && named(r, r.result_slug);
}
/** The records that have a share image of their own (tools/og/make_record_images.py). */
export function hasShareImage(qid: string): boolean {
  return fs.existsSync(path.join(process.cwd(), "public", "og", "q", `${qid}.jpg`));
}
export function recordForResult(slug: string): string | null {
  const m = readJson<Record<string, string>>("questions/by-result.json", {});
  return m[`/gap/${slug}/`] ?? null;
}

// ---- one status vocabulary ------------------------------------------------
// A word first, a shape second, never colour alone (the colour only tints
// the shape). Used by every template.

import { STATUS, statusWord, plainCheck, type StatusKey } from "./status";
export { STATUS, statusWord, plainCheck };
export type { StatusKey };

export function statusOf(r: Pick<RecordSummary, "kind" | "status" | "verdict" | "title">, history?: HistoryEvent[]): StatusKey {
  if (r.status === "no longer listed") {
    const last = [...(history || [])].reverse().find((e) => e.event === "status changed");
    const d = (last?.detail || "").toLowerCase();
    if (d.startsWith("now addressed")) return "addressed";
    if (d.startsWith("partly addressed")) return "partly";
    if (d.startsWith("study-specific note")) return "study-note";
    return "gone";
  }
  if (r.kind === "disagreement") {
    if (r.verdict === "genuine") return "real";
    if (isLessSure(r.verdict, r.title)) return "less-sure";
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
  disagreement_audit: { audited: number; by_verdict: Record<string, number>; genuine_share: number | null; less_sure: number;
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

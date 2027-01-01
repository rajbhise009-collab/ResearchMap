import { cleanTitle } from "./text";
// Client-side exports: BibTeX, RIS + CSV.
//
// - BibTeX cite keys are stable, collision-safe (paper id fallback for
//   any name/year collision), and never emit "undefined"/"null".
// - Values with LaTeX-sensitive characters (%, &, #, $, {, }, ~, ^, \, _)
//   are escaped. Non-ASCII characters pass through verbatim (BibTeX +
//   biber handles UTF-8 natively).
// - CSV escaping wraps every cell in double-quotes and doubles internal
//   double-quotes, per RFC 4180.
import { bareDoi } from "./doi";

export interface PaperLike {
  paper_id?: string;
  wid?: string;
  title?: string | null;
  year?: number | null;
  doi?: string | null;
  venue?: string | null;
  authors?: string[] | null;
  first_author_family?: string | null;
  /** how many authors the paper has, when `authors` holds only the first of them */
  n_authors?: number | null;
}

/** True when `authors` is the start of a longer list: an export must not pass it off as the whole. */
const cutShort = (p: PaperLike, held: string[]) => held.length > 0 && (p.n_authors ?? 0) > held.length;

// ---- BibTeX ------------------------------------------------------------

// Placeholder strings that can't collide with any other escape output —
// we substitute backslash/tilde/caret first, do the other escapes, then
// substitute the placeholders for their final \textbackslash{} etc. forms.
// Otherwise the { and } that appear inside \textbackslash{} would get
// re-escaped to \{ \}, corrupting the output.
const BS = "";
const TIL = "";
const CAR = "";

export function escapeLatex(s: string): string {
  return s
    .replace(/\\/g, BS)
    .replace(/~/g, TIL)
    .replace(/\^/g, CAR)
    .replace(/&/g, "\\&")
    .replace(/%/g, "\\%")
    .replace(/\$/g, "\\$")
    .replace(/#/g, "\\#")
    .replace(/_/g, "\\_")
    .replace(/{/g, "\\{")
    .replace(/}/g, "\\}")
    .replace(new RegExp(BS, "g"), "\\textbackslash{}")
    .replace(new RegExp(TIL, "g"), "\\textasciitilde{}")
    .replace(new RegExp(CAR, "g"), "\\textasciicircum{}");
}

/** Fold common Latin accents so citekeys stay readable for names like
 *  Müller / Éloïse. Not exhaustive — good enough for author families. */
function asciiFold(s: string): string {
  if (typeof (s as any).normalize === "function") {
    // NFKD → strip combining marks
    return s.normalize("NFKD").replace(/[̀-ͯ]/g, "")
            .replace(/ß/g, "ss").replace(/æ/g, "ae").replace(/œ/g, "oe")
            .replace(/Æ/g, "AE").replace(/Œ/g, "OE")
            .replace(/ø/g, "o").replace(/Ø/g, "O")
            .replace(/đ/g, "d").replace(/Đ/g, "D")
            .replace(/ł/g, "l").replace(/Ł/g, "L");
  }
  return s;
}

/** Stable cite key. First-author-family + year, else "researchmap<wid>".
 *  On collision (same family+year for two papers in the same export),
 *  the caller can suffix by wid; `citeKey` here returns the base and
 *  the collision resolver is `dedupeCiteKeys` below. Never returns a
 *  string containing "undefined"/"null"/"NaN". Handles accents so
 *  "Müller" → "mueller" not "mller". */
export function citeKey(p: PaperLike): string {
  const rawFam = p.first_author_family
    || (p.authors && p.authors[0] && p.authors[0].split(/\s+/).pop())
    || "";
  // Order matters: German conventions ü→ue, ö→oe, ä→ae BEFORE the
  // NFKD-strip fold (which would drop the umlaut and give "muller").
  const german = rawFam
    .replace(/ü/g, "ue").replace(/Ü/g, "Ue")
    .replace(/ö/g, "oe").replace(/Ö/g, "Oe")
    .replace(/ä/g, "ae").replace(/Ä/g, "Ae");
  const fam = asciiFold(german).replace(/[^A-Za-z]/g, "");
  const year = Number.isFinite(p.year as number) ? String(p.year) : "";
  const wid = (p.wid || (p.paper_id || "").split(":").pop() || "").replace(/[^A-Za-z0-9]/g, "");
  if (fam && year) return `${fam.toLowerCase()}${year}`;
  if (year && wid) return `researchmap${wid}${year}`;
  return `researchmap${wid || "paper"}`;
}

/** Deduplicate cite keys within an export by appending a-z on collisions.
 *  Preserves input order. */
export function dedupeCiteKeys(papers: PaperLike[]): string[] {
  const counts = new Map<string, number>();
  const out: string[] = [];
  for (const p of papers) {
    const base = citeKey(p);
    const n = counts.get(base) ?? 0;
    counts.set(base, n + 1);
    out.push(n === 0 ? base : `${base}${String.fromCharCode(96 + n)}`);
  }
  return out;
}

function bibField(name: string, value: string | null | undefined): string | null {
  if (value == null || value === "" || value === "undefined" || value === "null") return null;
  return `  ${name} = {${escapeLatex(String(value))}}`;
}

export function paperToBibtex(p: PaperLike, key: string): string {
  const authors = (p.authors || []).filter(
    (a) => a && a !== "undefined" && a !== "null"
  );
  const authorField = authors.length
    ? bibField("author", [...authors, ...(cutShort(p, authors) ? ["others"] : [])].join(" and "))
    : null;
  const fields = [
    bibField("title", cleanTitle(p.title) || null),
    authorField,
    bibField("year", Number.isFinite(p.year as number) ? String(p.year) : null),
    bibField("journal", p.venue || null),
    bibField("doi", bareDoi(p.doi)),
  ].filter((x): x is string => x !== null);
  const type = p.venue ? "article" : "misc";
  return `@${type}{${key},\n${fields.join(",\n")}\n}`;
}

export function papersToBibtex(papers: PaperLike[]): string {
  const keys = dedupeCiteKeys(papers);
  return papers.map((p, i) => paperToBibtex(p, keys[i])).join("\n\n");
}

// ---- RIS --------------------------------------------------------------
// RIS (Zotero, EndNote, Mendeley, Papers): one "TAG  - value" line per
// field, CRLF line endings, each record closed by "ER  - ". A value never
// spans lines (newlines become spaces); empty / "undefined" / "null"
// values are left out, never written.

function risLine(tag: string, value: string | number | null | undefined): string | null {
  if (value == null) return null;
  const v = String(value).replace(/[\r\n]+/g, " ").trim();
  if (!v || v === "undefined" || v === "null" || v === "NaN") return null;
  return `${tag}  - ${v}`;
}

export function paperToRis(p: PaperLike): string {
  const authors = (p.authors || []).filter((a) => a && a !== "undefined" && a !== "null");
  const rawDoi = bareDoi(p.doi);
  const doi = rawDoi && rawDoi !== "null" && rawDoi !== "undefined" ? rawDoi : null;
  const lines = [
    `TY  - ${p.venue ? "JOUR" : "GEN"}`,
    risLine("TI", cleanTitle(p.title) || null),
    ...authors.map((a) => risLine("AU", a)),
    cutShort(p, authors) ? risLine("N1", `First ${authors.length} of ${p.n_authors} authors`) : null,
    risLine("PY", Number.isFinite(p.year as number) ? String(p.year) : null),
    risLine("JO", p.venue || null),
    risLine("DO", doi),
    risLine("UR", doi ? `https://doi.org/${doi}` : null),
    risLine("ID", p.wid || (p.paper_id || "").split(":").pop() || null),
    "ER  - ",
  ].filter((x): x is string => x !== null);
  return lines.join("\r\n");
}

export function papersToRis(papers: PaperLike[]): string {
  return papers.map(paperToRis).join("\r\n\r\n") + "\r\n";
}

// ---- Markdown -----------------------------------------------------------

/** Markdown characters that would change how a title renders. */
export function escapeMarkdown(s: string): string {
  return s.replace(/[\\`*_{}\[\]<>#|]/g, (c) => `\\${c}`);
}

function clean(v: unknown): string | null {
  if (v == null) return null;
  const s = String(v).replace(/[\r\n]+/g, " ").trim();
  return !s || s === "undefined" || s === "null" || s === "NaN" ? null : s;
}

/** One reference per line, as a Markdown list item:
 *  "- Authors (year). *Title*. Venue. https://doi.org/…" — missing fields are
 *  left out, never written as "undefined". `heading` and `url` (the page the
 *  list came from) are optional. */
export function papersToMarkdown(papers: PaperLike[], heading?: string, url?: string): string {
  const lines: string[] = [];
  if (heading) lines.push(`## ${escapeMarkdown(heading)}`, "");
  for (const p of papers) {
    const authors = (p.authors || []).map(clean).filter((a): a is string => !!a);
    const who = authors.length > 3 ? `${authors[0]} et al.` : authors.join(", ");
    const year = Number.isFinite(p.year as number) ? String(p.year) : null;
    const rawDoi = clean(bareDoi(p.doi));
    const title = clean(cleanTitle(p.title)) || clean(p.wid) || clean((p.paper_id || "").split(":").pop()) || "Untitled";
    const parts = [
      [who && escapeMarkdown(who), year && `(${year})`].filter(Boolean).join(" "),
      `*${escapeMarkdown(title)}*`,
      clean(p.venue) ? escapeMarkdown(clean(p.venue) as string) : "",
    ].filter(Boolean);
    lines.push(`- ${parts.join(". ")}.${rawDoi ? ` https://doi.org/${rawDoi}` : ""}`);
  }
  if (url) lines.push("", `Source: ${url}`);
  return lines.join("\n") + "\n";
}

// ---- CSV --------------------------------------------------------------

export function csvCell(v: unknown): string {
  if (v == null || v === "undefined" || v === "null") return '""';
  let s = String(v);
  if (/^[=+\-@\t\r]/.test(s)) s = "'" + s;     // a spreadsheet shows it as text, never runs it
  return `"${s.replace(/"/g, '""')}"`;
}

export function toCsv(headers: string[], rows: Array<Array<unknown>>): string {
  const lines = [headers.map(csvCell).join(",")];
  for (const r of rows) lines.push(r.map(csvCell).join(","));
  return lines.join("\r\n") + "\r\n";
}

// ---- Trigger a browser download ----------------------------------------

// A double-click (or a stuck key) must not start the same download twice.
let lastDownload = { name: "", at: 0 };

export function downloadText(filename: string, mime: string, text: string) {
  if (typeof window === "undefined") return;
  const now = Date.now();
  if (lastDownload.name === filename && now - lastDownload.at < 1000) return;
  lastDownload = { name: filename, at: now };
  const blob = new Blob([text], { type: `${mime};charset=utf-8` });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  // Revoking immediately can cancel the download in some browsers.
  setTimeout(() => URL.revokeObjectURL(url), 30_000);
}

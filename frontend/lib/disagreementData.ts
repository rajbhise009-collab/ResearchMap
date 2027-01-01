// The disagreement records that stand, as rows for /dataset/disagreements.csv. Only our own words and bibliographic facts:
// the columns are listed here one by one, and a sentence of ours that repeats a run of words from either paper's abstract
// is left out (backend/tests/api/test_dataset.py checks the finished file again). Build time only.
import { getLibraries } from "./data";
import { getRecord, getRecords, plain, statusOf } from "./records";
import { paperInfo } from "./survey";
import { bareDoi } from "./doi";
import { toCsv } from "./exports";
import { absUrl } from "./site";

/** This many words in a row, the same as in an abstract, count as the paper's words and not ours. */
const RUN = 8;
const wordsOf = (s: string) => s.toLowerCase().match(/[\p{L}\p{N}]+/gu) ?? [];
function repeats(ours: string, theirs: string): boolean {
  const w = wordsOf(ours), all = ` ${wordsOf(theirs).join(" ")} `;
  for (let i = 0; i + RUN <= w.length; i++) if (all.includes(` ${w.slice(i, i + RUN).join(" ")} `)) return true;
  return false;
}

export const COLUMNS: Array<[string, string]> = [
  ["record_id", "Our permanent id for the record"],
  ["record_url", "The record’s page, with its history"],
  ["library", "The library the two papers come from"],
  ["question", "The question the two papers answer differently, in our words"],
  ["summary", "What each paper says, in our words, written by AI. Empty where our sentence was too close to an abstract"],
  ["first_listed", "The day the record was first listed"],
  ["last_checked", "The day it was last checked"],
  ["checked_by", "Who checked it. So far always AI, never a person"],
  ["checked_against", "What the check read: full texts or abstracts"],
  ["paper_1_title", "Title"], ["paper_1_year", "Year"], ["paper_1_doi", "DOI, where there is one"], ["paper_1_openalex", "OpenAlex id"],
  ["paper_2_title", "Title"], ["paper_2_year", "Year"], ["paper_2_doi", "DOI, where there is one"], ["paper_2_openalex", "OpenAlex id"],
];

export function disagreementRows(): Array<Record<string, string>> {
  const libs = new Map(getLibraries().libraries.map((l) => [l.slug, l]));
  return getRecords().filter((r) => r.kind === "disagreement" && statusOf(r) === "real").sort((a, b) => a.qid.localeCompare(b.qid)).map((r) => {
    const rec = getRecord(r.qid), lib = libs.get(r.library)!, check = rec.history.filter((h) => h.event === "audited").pop();
    const papers = rec.paper_ids.slice(0, 2).map((w) => paperInfo(lib, w));
    const own = (s: string) => (papers.some((p) => repeats(s, p.abstract)) ? "" : s);
    const said = /^Audit verdict: \w+\. Checked by AI against [^:]*: (.+)$/.exec(plain(check?.detail ?? ""))?.[1] ?? "";
    const row: Record<string, string> = { record_id: r.qid, record_url: absUrl(`/q/${r.qid}/`), library: lib.name, question: own(plain(rec.title_full ?? rec.title)), summary: own(said),
      first_listed: rec.first_seen ?? "", last_checked: check?.date ?? "", checked_by: rec.label?.name === "Researcher-reviewed" ? "a researcher" : "AI", checked_against: rec.checked_against ?? "" };
    papers.forEach((p, i) => Object.assign(row, { [`paper_${i + 1}_title`]: p.title, [`paper_${i + 1}_year`]: p.year ? String(p.year) : "", [`paper_${i + 1}_doi`]: bareDoi(p.doi) ?? "", [`paper_${i + 1}_openalex`]: p.wid }));
    return row;
  });
}
export const disagreementCsv = () => toCsv(COLUMNS.map(([c]) => c), disagreementRows().map((r) => COLUMNS.map(([c]) => r[c] ?? "")));

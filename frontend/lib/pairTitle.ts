// Most pairs flagged as disagreeing (not checked yet, or set aside after a check) have no title of their own in the data:
// they all say "Two papers disagree on the finding", or "Less sure: two papers may disagree". It is named here by its two papers, the same way on every page. Pure text, used by the build and the browser.
import { cleanTitle } from "./text";

export interface PairPaper { title?: string | null; year?: number | null }

/** A pair the AI audit was less sure about (verdict "artifact", second read "less_sure"): the data's title says so. */
export const isLessSure = (verdict: string | null | undefined, title: string | null | undefined) =>
  verdict === "artifact" && /^(less sure:|possible disagreement \(less sure\))/i.test(title ?? "");
export const unnamedPair = (verdict: string | null | undefined, title: string | null | undefined) =>
  verdict === "unaudited" || ((verdict === "artifact" || verdict === "duplicate") && /two papers (disagree on the finding|may disagree)/i.test(title ?? ""));

/** The two paper ids in a result's address (".../opp-contra-<library>-07-openalex-w1-openalex-w2/"). */
export const pairWids = (ref: string | null | undefined) =>
  [...(ref ?? "").matchAll(/openalex-(w\d+)/gi)].map((m) => m[1].toUpperCase()).slice(0, 2);

function short(p: PairPaper): string {
  const t = cleanTitle(p.title).replace(/\s+/g, " ").trim();
  const cut = t.length <= 64 ? t : t.slice(0, 63).replace(/\s+\S*$/, "").replace(/[\s,;:(–—-]+$/, "") + "…";
  return `“${cut}”${p.year ? ` (${p.year})` : ""}`;
}

/** null when either paper is unknown: the caller keeps the data's own line. `title` is that line: it tells a less sure pair from one set aside. */
export function pairTitle(a: PairPaper | null | undefined, b: PairPaper | null | undefined, verdict: string | null | undefined, title: string | null | undefined): string | null {
  const word = verdict === "unaudited" ? "Not yet checked" : isLessSure(verdict, title) ? "Possible disagreement (less sure)" : "Set aside";
  return a?.title && b?.title ? `${word}: ${short(a)} and ${short(b)}` : null;
}

/** Titles by result slug. Two papers flagged on several claims get "flag 2 of 5", in the order of their addresses. */
export function namePairs(rows: Array<{ slug: string; verdict?: string | null; title: string }>, paper: (wid: string) => PairPaper | undefined): Map<string, string> {
  type R = (typeof rows)[number];
  const same = new Map<string, R[]>();
  for (const r of [...rows].sort((x, y) => (x.slug < y.slug ? -1 : 1))) {
    const k = [r.verdict === "unaudited", ...pairWids(r.slug).sort()].join(" "); same.set(k, [...(same.get(k) ?? []), r]);
  }
  const out = new Map<string, string>();
  for (const group of same.values()) group.forEach((r, i) => {
    const [a, b] = pairWids(group[0].slug);
    const t = pairTitle(paper(a), paper(b), r.verdict, r.title);
    if (t) out.set(r.slug, group.length > 1 ? `${t}, flag ${i + 1} of ${group.length}` : t);
  });
  return out;
}

/** Flagged pairs of one library that nobody has checked: not "none found", and not counted as disagreements either. */
export const waitingPairs = (f: { disagreement_check?: { flagged?: number | null; confirmed?: number | null; set_aside?: number | null } | null } | null | undefined) =>
  Math.max(0, (f?.disagreement_check?.flagged ?? 0) - (f?.disagreement_check?.confirmed ?? 0) - (f?.disagreement_check?.set_aside ?? 0));
export const waitingLine = (n: number) => `${n.toLocaleString("en")} possible disagreement${n === 1 ? " was" : "s were"} flagged and not checked yet, so ${n === 1 ? "it is not" : "none is"} counted`;

// The evidence behind a question record, at build time: each claim (or open
// question, or limitation) as the extraction recorded it, the paper it comes
// from, and the closest sentence in that paper's abstract, matched by code
// (word overlap). The extractor never recorded the exact sentence, so the
// match is labelled as a match, never presented as a quote of the claim.
import { readFromLibrary } from "./data";
import type { LibraryManifest } from "./types";

const STOP = new Set(["the", "and", "for", "with", "that", "this", "from", "are", "was", "were", "not", "but", "its",
  "has", "have", "had", "into", "than", "their", "there", "these", "those", "which", "who", "whom", "also", "such",
  "may", "can", "our", "they", "them", "more", "less", "other", "between", "among", "about", "over", "under"]);
const words = (s: string) => new Set((s.toLowerCase().match(/[a-z0-9-]{3,}/g) || []).filter((w) => !STOP.has(w)));
export const MATCH_MIN = 0.4;

export interface EvidenceItem {
  label: string; text: string; wid: string; title: string | null; read_from: string;
  closest: string | null;
  /** The closest sentence cut into runs; true marks a word the claim shares with it (same tokenizer as the match). */
  closestParts: Array<[string, boolean]> | null;
}

/** Cut a sentence into runs, marking each word the claim shares with it. Whitespace and punctuation stay unmarked. */
export function markedParts(claim: string, sentence: string): Array<[string, boolean]> {
  const cw = words(claim);
  const parts: Array<[string, boolean]> = [];
  let last = 0;
  for (const m of Array.from(sentence.matchAll(/[A-Za-z0-9-]{3,}/g))) {
    const hit = cw.has(m[0].toLowerCase());
    if (!hit) continue;
    const at = m.index ?? 0;
    if (at > last) parts.push([sentence.slice(last, at), false]);
    parts.push([m[0], true]);
    last = at + m[0].length;
  }
  if (last < sentence.length) parts.push([sentence.slice(last), false]);
  // merge a marked word and the single space between two marked words into one highlighted run
  const out: Array<[string, boolean]> = [];
  for (let i = 0; i < parts.length; i++) {
    const [t, h] = parts[i];
    const prev = out[out.length - 1];
    if (!h && t === " " && prev?.[1] && parts[i + 1]?.[1]) { prev[0] += t; continue; }
    if (h && prev?.[1]) { prev[0] += t; continue; }
    out.push([t, h]);
  }
  return out;
}

function closestSentence(claim: string, abstract: string | null | undefined): string | null {
  if (!abstract) return null;
  const cw = words(claim);
  if (!cw.size) return null;
  let best: [number, string] = [0, ""];
  for (const s of abstract.split(/(?<=[.!?])\s+(?=[A-Z0-9])/)) {
    const sw = words(s);
    let hit = 0;
    cw.forEach((w) => { if (sw.has(w)) hit += 1; });
    const score = hit / cw.size;
    if (score > best[0]) best = [score, s.trim()];
  }
  return best[0] >= MATCH_MIN ? best[1] : null;
}

interface Card {
  gap_type?: string; a_text?: string; b_text?: string; a_paper_id?: string; b_paper_id?: string;
  evidence_trail?: Array<{ kind: string; text?: string | null; paper_id?: string | null }>;
}
interface PaperJson { title?: string | null; abstract?: string | null; input_source?: string | null }

export function evidenceFor(lib: LibraryManifest, slug: string): EvidenceItem[] {
  let card: Card;
  try { card = readFromLibrary<Card>(lib, `opportunity/${slug}.json`); } catch { return []; }
  const raw: Array<[string, string, string]> = [];
  if (card.gap_type === "disagreement" && card.a_text && card.b_text && card.a_paper_id && card.b_paper_id) {
    raw.push(["First claim, as extracted", card.a_text, card.a_paper_id], ["Second claim, as extracted", card.b_text, card.b_paper_id]);
  } else {
    const KIND: Record<string, string> = { future_work: "Future-work item, as extracted",
                                           limitation: "Limitation, as extracted", claim: "Claim, as extracted" };
    for (const t of card.evidence_trail || []) {
      if (t.text && t.paper_id && KIND[t.kind]) raw.push([KIND[t.kind], t.text, t.paper_id]);
    }
  }
  return raw.map(([label, text, pid]) => {
    const wid = pid.replace(/^openalex:/, "").split(":")[0];
    let p: PaperJson = {};
    try { p = readFromLibrary<PaperJson>(lib, `paper/${wid}.json`); } catch { /* paper page missing */ }
    const closest = closestSentence(text, p.abstract);
    return { label, text, wid, title: p.title ?? null,
             read_from: p.input_source === "fulltext" ? "the full text" : "the abstract",
             closest, closestParts: closest ? markedParts(text, closest) : null };
  });
}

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
    raw.push(["First claim", card.a_text, card.a_paper_id], ["Second claim", card.b_text, card.b_paper_id]);
  } else {
    const KIND: Record<string, string> = { future_work: "The open question, as the paper states it",
                                           limitation: "A limitation the paper reports", claim: "A claim" };
    for (const t of card.evidence_trail || []) {
      if (t.text && t.paper_id && KIND[t.kind]) raw.push([KIND[t.kind], t.text, t.paper_id]);
    }
  }
  return raw.map(([label, text, pid]) => {
    const wid = pid.replace(/^openalex:/, "").split(":")[0];
    let p: PaperJson = {};
    try { p = readFromLibrary<PaperJson>(lib, `paper/${wid}.json`); } catch { /* paper page missing */ }
    return { label, text, wid, title: p.title ?? null,
             read_from: p.input_source === "fulltext" ? "the full text" : "the abstract",
             closest: closestSentence(text, p.abstract) };
  });
}

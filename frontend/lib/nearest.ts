// The abstract sentence that shares the most words with an extracted claim. Claims carry no exact source position yet
// (source_sentence_id is empty in this release), so pages show this nearest sentence and say that it is the nearest one,
// found by word overlap, not a quotation the claim was taken from. Pure: usable on the server and in the browser.
export function nearestSentence(claim: string, abstract: string | null | undefined): { sentence: string; shared: number } | null {
  if (!abstract) return null;
  const norm = (w: string) => w.toLowerCase().replace(/[^a-z0-9-]/g, "");
  const cw = new Set(claim.split(/\s+/).map(norm).filter((w) => w.length > 3));
  let best: { sentence: string; shared: number } | null = null;
  for (const s of abstract.split(/(?<=[.!?])\s+(?=[A-Z0-9])/)) {
    const shared = new Set(s.split(/\s+/).map(norm).filter((w) => cw.has(w))).size;
    if (shared >= 3 && (!best || shared > best.shared)) best = { sentence: s.trim(), shared };
  }
  return best;
}

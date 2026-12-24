// Author lines from OpenAlex names (data/openalex_meta.json): "A", "A and B", "A, B and C", "A, B, C and 5 others".
// Names are shown as OpenAlex gives them, in its order; nothing is shortened or guessed.
export function authorLine(names: string[] | null | undefined, total?: number | null): string | null {
  const ns = (names ?? []).filter(Boolean);
  if (!ns.length) return null;
  const n = Math.max(total ?? ns.length, ns.length);
  if (n === 1) return ns[0];
  if (n === 2 && ns.length === 2) return `${ns[0]} and ${ns[1]}`;
  if (n === 3 && ns.length === 3) return `${ns[0]}, ${ns[1]} and ${ns[2]}`;
  const shown = ns.slice(0, 3);
  const more = n - shown.length;
  return more > 0 ? `${shown.join(", ")} and ${more} ${more === 1 ? "other" : "others"}` : shown.join(", ");
}

// OpenAlex open-access status in words. "Free to read" means a free copy exists somewhere; it says nothing about
// what ResearchMap read (that is "Full text read" / "Summary only").
export function oaWords(isOa: boolean | null | undefined): string | null {
  if (isOa == null) return null;
  return isOa ? "Free to read" : "No free copy known";
}
export const OA_NOTE = "OpenAlex, an open catalogue of research, lists a free copy of this paper online. It is not what ResearchMap read.";

// The longer form for a paper page: up to `max` names, then "and N others".
export function authorLineLong(names: string[] | null | undefined, total?: number | null, max = 12): string | null {
  const ns = (names ?? []).filter(Boolean);
  if (!ns.length) return null;
  const n = Math.max(total ?? ns.length, ns.length);
  if (n <= max && ns.length === n) {
    return n === 1 ? ns[0] : `${ns.slice(0, -1).join(", ")} and ${ns[n - 1]}`;
  }
  const shown = ns.slice(0, Math.min(max - 2, ns.length));
  const more = n - shown.length;
  return `${shown.join(", ")} and ${more} ${more === 1 ? "other" : "others"}`;
}

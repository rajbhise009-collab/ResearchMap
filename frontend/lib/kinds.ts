// The four kinds of result, named once. Every page that names a kind (home, library pages, lists, records,
// search results, the palette) takes the name from here, so a visitor meets one word for each kind everywhere.
// The words follow docs/design/survey-spec.md ("Voice and copy rules"). Counts come from the data, never from here.

export type KindKey = "open" | "real" | "limit" | "method";

export const KINDS: Record<KindKey, { one: string; many: string; blurb: string }> = {
  open:   { one: "Open question", many: "Open questions",
            blurb: "A paper said it needed studying. Nothing later in the library followed it up." },
  real:   { one: "Disagreement", many: "Disagreements",
            blurb: "Two papers’ findings conflict; an AI audit during the build confirmed it (no person has reviewed it yet)." },
  limit:  { one: "Recurring limit", many: "Recurring limits",
            blurb: "Several independent teams hit the same wall." },
  method: { one: "Method that might transfer", many: "Methods that might transfer",
            blurb: "A method from one area looks related to a problem in another. Not yet verified." },
};

/** The scorer types in site-facts.json, and the reader-facing kind ids in language.json, mapped to a kind. */
export const KIND_OF_SCORER: Record<string, KindKey> = {
  orphaned_future_work: "open", unresolved_contradictions: "real", persistent_limitations: "limit", structural_holes: "method",
};
export const KIND_OF_LANG: Record<string, KindKey> = {
  unfollowed_future_work: "open", disagreement: "real", unaddressed_limitation: "limit", method_transfer: "method",
};
/** The kinds in the order every page lists them. */
export const KIND_ORDER: KindKey[] = ["real", "open", "limit", "method"];

/** "1 open question", "63 open questions" (lower case, for running text). */
export function kindCount(n: number, key: KindKey): string {
  const k = KINDS[key];
  return `${n.toLocaleString("en")} ${(n === 1 ? k.one : k.many).toLowerCase()}`;
}

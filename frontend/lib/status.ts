// The one status vocabulary, with no file access so client components can import it. A word first, a shape second,
// never colour alone. lib/records.ts re-exports it for the server pages.
import type { GlyphShape } from "../app/components/Glyph";

export type StatusKey = "open" | "partly" | "addressed" | "real" | "set-aside" | "unchecked" | "limit" | "gone";
export const STATUS: Record<StatusKey, { word: string; shape: GlyphShape; explain: string }> = {
  open: { word: "Open", shape: "circle", explain: "No paper in this library was found to take it up." },
  partly: { word: "Partly addressed", shape: "half", explain: "A later paper took up part of it." },
  addressed: { word: "Addressed", shape: "dot", explain: "A later paper in this library was judged to address it." },
  real: { word: "Disagreement: real", shape: "diamond", explain: "Audited by AI during the build against the papers’ abstracts: the claims conflict. No person has reviewed it yet." },
  "set-aside": { word: "Disagreement: set aside", shape: "diamond-open",
                 explain: "Audited by AI during the build: the papers measure different things, or one restates the other." },
  unchecked: { word: "Not yet checked", shape: "circle-dash", explain: "Flagged by code; not audited yet, by AI or by a person." },
  limit: { word: "Recurring limit", shape: "triangle", explain: "Several independent teams report the same wall." },
  gone: { word: "No longer listed", shape: "dash", explain: "It left the library's results; its history stays here." },
};

/** The status a result card carries, from its kind and hand-check verdict (the same words the question records use).
 *  Method leads have no status of their own: they are drawn with the "might transfer" mark and word instead. */
export function statusForResult(kindId?: string | null, verdict?: string | null): StatusKey | null {
  if (kindId === "disagreement") {
    return verdict === "genuine" ? "real" : verdict === "artifact" || verdict === "duplicate" || verdict === "set_aside" ? "set-aside" : "unchecked";
  }
  if (kindId === "unfollowed_future_work") return "open";
  if (kindId === "unaddressed_limitation") return "limit";
  return null;
}

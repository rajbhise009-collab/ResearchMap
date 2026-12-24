// The one status vocabulary, with no file access so client components can import it. A word first, a shape second,
// never colour alone. lib/records.ts re-exports it for the server pages.
import type { GlyphShape } from "../app/components/Glyph";
import { isLessSure } from "./pairTitle";

export type StatusKey = "open" | "partly" | "addressed" | "real" | "less-sure" | "set-aside" | "unchecked" | "limit" | "study-note" | "gone";
export const STATUS: Record<StatusKey, { word: string; shape: GlyphShape; explain: string }> = {
  open: { word: "Open", shape: "circle", explain: "No paper in this library was found to take it up." },
  partly: { word: "Partly addressed", shape: "half", explain: "A later paper took up part of it." },
  addressed: { word: "Addressed", shape: "dot", explain: "A later paper in this library was judged to address it." },
  real: { word: "Likely disagreement (AI-checked)", shape: "diamond", explain: "An AI compared the two claims with the papers’ own words (full text where it could be read, otherwise the abstract) and found that they conflict. No person has reviewed it yet." },
  "less-sure": { word: "Possible disagreement (less sure)", shape: "diamond-open",
                 explain: "Less sure means the findings differ, but so does something else: who was studied, what was measured, or how. An AI judged this during the build. It is not counted as a disagreement." },
  "set-aside": { word: "Set aside: not a disagreement", shape: "diamond-open",
                 explain: "Set aside means an AI found that both findings can hold at the same time, or that the pair repeats another one. It is not counted." },
  unchecked: { word: "Not yet checked", shape: "circle-dash", explain: "Flagged by code; not checked yet, by AI or by a person." },
  limit: { word: "Recurring limit", shape: "triangle", explain: "Several independent teams report the same wall." },
  "study-note": { word: "Study-specific note", shape: "dash", explain: "A study-specific note is the authors’ own to-do for their one study or tool, not a question the wider field could take up. Not counted as an open question." },
  gone: { word: "No longer listed", shape: "dash", explain: "It left the library's results; its history stays here." },
};

/** The status in words. A pair that repeats another one says so instead of "not a disagreement". */
export const statusWord = (key: StatusKey, verdict?: string | null) =>
  key === "set-aside" && verdict === "duplicate" ? "Set aside: same as another pair" : STATUS[key].word;

/** Dated history and label notes are stored as they were first written and never edited; the reader sees the check's result in plain words. */
const CHECK_RESULT: Record<string, string> = { genuine: "likely disagreement", artifact: "not a clear disagreement", duplicate: "same as another pair" };
export const plainCheck = (text: string) =>
  text.replace(/\b(?:Audit verdict|Verdict): (genuine|artifact|duplicate)\b/g, (_, v: string) => `AI check result: ${CHECK_RESULT[v]}`)
    .replace(/\bAudited by AI during build\b/g, "Checked by AI during the build");

/** The status a result card carries, from its kind and hand-check verdict (the same words the question records use).
 *  Method leads have no status of their own: they are drawn with the "might transfer" mark and word instead. */
export function statusForResult(kindId?: string | null, verdict?: string | null, title?: string | null): StatusKey | null {
  if (kindId === "disagreement") {
    return verdict === "genuine" ? "real" : isLessSure(verdict, title) ? "less-sure" : verdict === "artifact" || verdict === "duplicate" || verdict === "set_aside" ? "set-aside" : "unchecked";
  }
  if (kindId === "unfollowed_future_work") return "open";
  if (kindId === "unaddressed_limitation") return "limit";
  return null;
}

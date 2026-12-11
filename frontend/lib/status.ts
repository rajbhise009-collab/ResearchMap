// The one status vocabulary, free of server-only code so client components can read it too (lib/records.ts re-exports
// it). A word first, a shape second, never colour alone (the colour only tints the shape). Status, not kind, decides
// the glyph: a disagreement nobody has checked by hand is "Not yet checked" with the dashed circle, never the hollow
// diamond of a set-aside one and never the filled diamond of a real one.
import type { GlyphShape } from "../app/components/Glyph";

export type StatusKey = "open" | "partly" | "addressed" | "real" | "set-aside" | "unchecked" | "limit" | "gone";
export const STATUS: Record<StatusKey, { word: string; shape: GlyphShape; explain: string }> = {
  open: { word: "Open", shape: "circle", explain: "No paper in this library has taken it up yet." },
  partly: { word: "Partly addressed", shape: "half", explain: "A later paper took up part of it." },
  addressed: { word: "Addressed", shape: "dot", explain: "A later paper in this library was judged to address it." },
  real: { word: "Disagreement: real", shape: "diamond", explain: "Checked by hand against the papers: the claims conflict." },
  "set-aside": { word: "Disagreement: set aside", shape: "diamond-open",
                 explain: "Checked by hand: the papers measure different things, or one restates the other." },
  unchecked: { word: "Not yet checked", shape: "circle-dash", explain: "Flagged by code; nobody has checked it by hand yet." },
  limit: { word: "Recurring limit", shape: "triangle", explain: "Several independent teams report the same wall." },
  gone: { word: "No longer listed", shape: "dash", explain: "It left the library's results; its history stays here." },
};


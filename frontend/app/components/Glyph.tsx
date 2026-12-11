import type { ReactNode } from "react";

export type GlyphShape = "circle" | "half" | "dot" | "diamond" | "diamond-open" | "circle-dash" | "triangle" | "dash"
  | "bridge";

/** The mark shapes. Colour only tints the shape; the word beside it always says what it is.
 *  In the light theme every shape has an ink outline (--mark-edge) so it holds 3:1 on paper. */
export function Glyph({ shape, size = 14 }: { shape: GlyphShape; size?: number }) {
  const edge = { stroke: "var(--mark-edge)", strokeWidth: 1.6 };
  let body: ReactNode;
  switch (shape) {
    case "circle": body = <circle cx="8" cy="8" r="5.2" fill="var(--flag)" {...edge} />; break;
    case "half": body = <><circle cx="8" cy="8" r="5.2" fill="none" stroke="var(--ink)" strokeWidth="1.6" />
      <path d="M8 2.8a5.2 5.2 0 0 0 0 10.4Z" fill="var(--ink)" /></>; break;
    case "dot": body = <circle cx="8" cy="8" r="5.2" fill="var(--ink)" stroke="var(--ink)" strokeWidth="1.6" />; break;
    case "diamond": body = <path d="M8 2 14 8 8 14 2 8Z" fill="var(--fault)" {...edge} strokeLinejoin="round" />; break;
    case "diamond-open": body = <path d="M8 2.4 13.6 8 8 13.6 2.4 8Z" fill="none" stroke="var(--ink)" strokeWidth="1.6" strokeLinejoin="round" />; break;
    case "circle-dash": body = <circle cx="8" cy="8" r="5.2" fill="none" stroke="var(--ink)" strokeWidth="1.6" strokeDasharray="2.2 2.2" />; break;
    case "triangle": body = <path d="M8 2.2 14 13H2Z" fill="var(--ridge)" {...edge} strokeLinejoin="round" />; break;
    case "dash": body = <path d="M3 8h10" stroke="var(--ink)" strokeWidth="2" strokeLinecap="round" />; break;
    case "bridge": body = <><circle cx="4" cy="10" r="2.4" fill="var(--bridge)" {...edge} /><circle cx="12" cy="10" r="2.4" fill="var(--bridge)" {...edge} />
      <path d="M4 7.2Q8 2.8 12 7.2" fill="none" stroke="var(--ink)" strokeWidth="1.4" strokeDasharray="2 2" /></>; break;
  }
  return <svg className="glyph" data-shape={shape} width={size} height={size} viewBox="0 0 16 16" aria-hidden="true" focusable="false">{body}</svg>;
}

// The consumer-facing primitives. Every string these render comes from the
// translation layer (public/data/language.json, authored in Python) or from
// a paper's own words — never invented here.

import type { PlainCaveat } from "../../lib/types";

/** Strength as a word, with the sentence that says what the word means.
 *  No bar, no percentage, no colour that implies a score. */
export function Strength({ label, meaning, showMeaning = false }: {
  label: string;
  meaning?: string;
  showMeaning?: boolean;
}) {
  const cls = label === "Strong" ? "strong"
    : label === "Worth a look" ? "look"
    : "unverified";
  return (
    <>
      <span className={`strength ${cls}`}>{label}</span>
      {showMeaning && meaning && <p className="strength-meaning">{meaning}</p>}
    </>
  );
}

/** A caveat as a compact label right under the result; tap (or Enter) opens
 *  the full reason. A native <details>: works without JavaScript and the text
 *  is in the page for search and screen readers. Owner decision 2026-12-09
 *  (previously always open). Health notes, the distress message, "Research
 *  preview" and "Not yet validated" are not caveats and stay fully visible. */
export function Caveat({ label, children, className = "", style }: {
  label: string; children: React.ReactNode; className?: string; style?: React.CSSProperties;
}) {
  return (
    <details className={`caveat caveat-compact ${className}`.trim()} style={style}>
      <summary><span className="cav-label">{label}</span></summary>
      <div className="cav-text">{children}</div>
    </details>
  );
}

export function Caveats({ items }: { items: PlainCaveat[] }) {
  if (!items?.length) return null;
  return (
    <div className="caveats">
      {items.map((c) => <Caveat key={c.code} label={c.label}>{c.text}</Caveat>)}
    </div>
  );
}

export function Tag({ children, warn = false, title }: {
  children: React.ReactNode; warn?: boolean; title?: string;
}) {
  return <span className={warn ? "tag warn" : "tag"} title={title}>{children}</span>;
}

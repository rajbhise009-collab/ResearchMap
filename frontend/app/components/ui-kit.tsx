// The design system's server-safe pieces (no state): page header, status label, information state, tooltip, empty /
// error / unavailable states. Styles: components/system.css. Every screen composes these; nothing is one-off.
import type { ReactNode } from "react";
import { Glyph, type GlyphShape } from "./Glyph";

export type Role = "open" | "limit" | "transfer" | "conflict";
const ROLE: Record<Role, { shape: GlyphShape; one: string; many: string }> = {
  open:     { shape: "circle",   one: "Open question",              many: "Open questions" },
  limit:    { shape: "triangle", one: "Recurring limit",            many: "Recurring limits" },
  transfer: { shape: "bridge",   one: "Method that might transfer", many: "Methods that might transfer" },
  conflict: { shape: "diamond",  one: "Disagreement",               many: "Disagreements" },
};
/** The kind keys used elsewhere (lib/kinds.ts) mapped to a role. */
export const ROLE_OF_KIND: Record<string, Role> = { open: "open", real: "conflict", limit: "limit", method: "transfer",
  "open question": "open", disagreement: "conflict", limitation: "limit", "method transfer": "transfer" };

/** A status is always its shape and its word, never colour alone. */
export function StatusLabel({ role, n, children }: { role: Role; n?: number; children?: ReactNode }) {
  const r = ROLE[role];
  return (
    <span className="status-label" data-role={role}>
      <Glyph shape={r.shape} />
      {children ?? (n === undefined ? r.one : n === 1 ? r.one : r.many)}
      {n !== undefined && <span className="n">{n}</span>}
    </span>
  );
}

/** Reported (from the source), missing (not available in this release) or unverified (extracted by a model, not checked). */
export function InfoState({ state, children }: { state: "reported" | "missing" | "unverified"; children?: ReactNode }) {
  const word = { reported: "Reported", missing: "Not extracted", unverified: "Not yet verified" }[state];
  return <span className="info-state" data-state={state}>{children ?? word}</span>;
}

export function PageHeader({ kicker, title, lede, actions, id }: {
  kicker?: ReactNode; title: ReactNode; lede?: ReactNode; actions?: ReactNode; id?: string;
}) {
  return (
    <header className="page-head">
      {kicker && <p className="ph-kicker">{kicker}</p>}
      <h1 id={id}>{title}</h1>
      {lede && <p className="ph-lede">{lede}</p>}
      {actions && <div className="ph-actions">{actions}</div>}
    </header>
  );
}

/** A tooltip on hover and on keyboard focus. The bubble's text is also in the page (not only on hover). */
export function Tip({ text, children }: { text: string; children: ReactNode }) {
  return (
    <span className="tip">
      {children}
      <span className="tip-bubble" role="tooltip">{text}</span>
    </span>
  );
}

export function StateBox({ kind = "empty", title, children, action }: {
  kind?: "empty" | "error" | "unavailable"; title: string; children?: ReactNode; action?: ReactNode;
}) {
  const k = { empty: "Nothing here yet", error: "Something went wrong", unavailable: "Not available in this release" }[kind];
  return (
    <div className="state" data-kind={kind} role={kind === "error" ? "alert" : undefined}>
      <span className="state-k">{k}</span>
      <h3>{title}</h3>
      {children && <p>{children}</p>}
      {action}
    </div>
  );
}

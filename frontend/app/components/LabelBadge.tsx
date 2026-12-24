"use client";
// A verification label as text, with a one-line explanation on tap. Plain outline, the same for every label: nothing
// here looks like a score, a rank or a grade.
import { useId, useState } from "react";
import { useLabels, labelOf } from "../../lib/labels";
import { plainCheck } from "../../lib/status";
import { longDate } from "./StatusChange";

export function LabelBadgeView({ name, definition, since, pending, pendingNote }: {
  name: string; definition: string; since?: string | null; pending?: string | null; pendingNote?: string;
}) {
  const [open, setOpen] = useState(false);
  const id = useId();
  return (
    <span className="lbl">
      <button type="button" className="lbl-btn" aria-expanded={open} aria-controls={id} onClick={() => setOpen((o) => !o)}>
        {name}
      </button>
      {pending && <span className="lbl-pending">Pending review since {longDate(pending)}</span>}
      {open && (
        <span id={id} className="lbl-why" role="note">
          {plainCheck(definition)}{since ? ` Set on ${longDate(since)}.` : ""}{pending && pendingNote ? ` ${pendingNote}` : ""}
        </span>
      )}
    </span>
  );
}

export function LabelBadge({ slug }: { slug: string }) {
  const ix = useLabels();
  const l = labelOf(ix, slug);
  return <LabelBadgeView name={l.name} definition={ix.definitions[l.index]} since={l.since} pending={l.pending}
                         pendingNote={ix.pending_note} />;
}

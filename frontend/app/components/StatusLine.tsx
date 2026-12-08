import { STATUS, type StatusKey } from "../../lib/records";

/** One status vocabulary: a word and a shape (the colour only tints the shape). */
export default function StatusLine({ status, explain = false }: { status: StatusKey; explain?: boolean }) {
  const s = STATUS[status];
  return (
    <>
      <span className={`status status-${status}`}>
        <span className="glyph" aria-hidden="true">{s.glyph}</span>
        <span>{s.word}</span>
      </span>
      {explain && <p className="status-explain">{s.explain}</p>}
    </>
  );
}

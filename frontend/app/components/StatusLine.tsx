import { STATUS, type StatusKey } from "../../lib/status";
import { Glyph } from "./Glyph";

/** The one Status component: a glyph and a word on every page, never colour alone. */
export default function StatusLine({ status, explain = false, detail, word }: { status: StatusKey; explain?: boolean; detail?: string; word?: string }) {
  const s = STATUS[status];
  return (
    <>
      <span className={`status status-${status}`}>
        <Glyph shape={s.shape} />
        <span>{word ?? s.word}</span>
        {detail && <span className="st-sub"> {detail}</span>}
      </span>
      {explain && <p className="status-explain">{s.explain}</p>}
    </>
  );
}
